"""Başka bir projenin gerçek aramasına bağlanır.

Proje kendi ortamında, ayrı bir program olarak çalışır; paketleri bizimkilerle karışmaz ve kodu
değişmez. Aradaki köprü, satır başına bir JSON konuşur:

    giden: {"soru": "yanığa ne yapılır", "limit": 10}
    gelen: {"sonuclar": [["parça kimliği", 0.83], ...]}   ya da   {"hata": "mesaj"}

Kullanıcının kendi projesinde ilk satır {"parcalar": true} olur; cevap da
{"parcalar": {"parça kimliği": "metin", ...}}.
"""

import json
import os
import queue
import subprocess
import tempfile
import threading
from collections.abc import Collection, Sequence
from pathlib import Path

# İlk cevap paket kurulumunu, model indirmeyi ve dizin kurmayı bekleyebilir. Parça listesi ve arama
# için ayrı ayrı geçerlidir: çoğu proje modelini ve dizinini ilk aramada yükler.
FIRST_TIMEOUT = 1800.0
TIMEOUT = 120.0


class ExternalError(RuntimeError):
    """Dış arama başlatılamadı, durdu veya anlaşmaya uymayan bir cevap verdi."""


class SearchLimitReached(ExternalError):
    """Kullanıcının koyduğu arama sınırı doldu; projeye yeni arama gönderilmedi."""


class ExternalSearch:
    """Dış projenin aramasını, kendi aramalarımızla aynı `search` işleviyle sunar."""

    def __init__(
        self,
        command: Sequence[str],
        folder: Path,
        known_ids: Collection[str],
        first_timeout: float = FIRST_TIMEOUT,
        timeout: float = TIMEOUT,
    ) -> None:
        self._known = frozenset(known_ids)
        self.max_searches: int | None = None  # ücretli servis kullanan projeler için kesin sınır
        self._first_timeout, self._timeout = first_timeout, timeout
        self._answered: set[bool] = set()  # hangi tür istek en az bir kez cevap aldı
        # Aynı metin farklı koşularda yinelenir; bütçeyi Lab sayar, burası yalnızca süre kazandırır.
        self._seen: dict[tuple[str, int], list[tuple[str, float]]] = {}
        self.repeated = 0  # aynı kimliği birden çok kez döndüren arama sayısı
        self._log = tempfile.TemporaryFile()
        # Bizim sanal ortamımız dış projeye sızmasın.
        env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
        try:
            self._process = subprocess.Popen(
                list(command),
                cwd=folder,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=self._log,
            )
        except OSError as error:
            self._log.close()
            raise ExternalError(f"dış arama başlatılamadı: {error}") from error
        # Windows'ta borudan süreli okuma yok; satırları ayrı bir iş parçacığı okur.
        self._lines: queue.Queue[bytes | None] = queue.Queue()
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        for line in self._process.stdout:
            self._lines.put(line)
        self._lines.put(None)

    def _fail(self, message: str) -> ExternalError:
        self.close(force=True)
        return ExternalError(message)

    def _log_tail(self) -> str:
        self._log.seek(0)
        lines = self._log.read().decode("utf-8", errors="replace").strip().splitlines()
        return "\n".join(lines[-15:]) or "(hata çıktısı yok)"

    def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        if self._process.stdin.closed:
            raise ExternalError("dış arama kapalı")
        if (query, limit) in self._seen:
            return list(self._seen[query, limit])
        if self.max_searches is not None and self.search_count >= self.max_searches:
            raise SearchLimitReached(f"arama sınırı doldu ({self.max_searches})")
        line = self._ask({"soru": query, "limit": limit})
        self._seen[query, limit] = self._parse(line)[:limit]
        return list(self._seen[query, limit])

    def passages(self) -> dict[str, str]:
        """Projenin bütün parçaları; bundan sonra yalnızca bu kimlikler kabul edilir."""
        line = self._ask({"parcalar": True})
        try:
            passages = dict(self._reply(line)["parcalar"])
        except (ValueError, KeyError, TypeError) as error:
            raise self._fail(f"dış aramanın cevabı anlaşılamadı: {line[:200]!r}") from error
        self._known = frozenset(passages)
        return passages

    @property
    def search_count(self) -> int:
        """Projeye gerçekten gönderilen arama sayısı."""
        return len(self._seen)

    def _ask(self, request: dict) -> bytes:
        is_search = "soru" in request
        wait = self._timeout if is_search in self._answered else self._first_timeout
        try:
            # json.dumps ASCII üretir: iki tarafın karakter kodlaması farklı olsa da bozulmaz.
            self._process.stdin.write(json.dumps(request).encode() + b"\n")
            self._process.stdin.flush()
            line = self._lines.get(timeout=wait)
        except OSError:
            line = None
        except queue.Empty:
            raise self._fail(f"dış arama {wait:.0f} saniyede cevap vermedi") from None
        if line is None:
            self._process.wait(timeout=10)
            raise self._fail(f"dış arama durdu:\n{self._log_tail()}")
        self._answered.add(is_search)
        return line

    def _reply(self, line: bytes) -> dict:
        reply = json.loads(line)
        if "hata" in reply:
            closed = any(sign in reply["hata"] for sign in ("refused", "10061"))
            hint = "\nProjenizin servisi açık mı?" if closed else ""
            raise self._fail(f"dış arama hata verdi: {reply['hata']}{hint}")
        return reply

    def _parse(self, line: bytes) -> list[tuple[str, float]]:
        try:
            reply = self._reply(line)
            rows = [(str(passage_id), float(score)) for passage_id, score in reply["sonuclar"]]
        except (ValueError, KeyError, TypeError) as error:
            raise self._fail(f"dış aramanın cevabı anlaşılamadı: {line[:200]!r}") from error
        if unknown := [passage_id for passage_id, _ in rows if passage_id not in self._known]:
            # Sessizce geçmek, eşleşmeyen kimlikleri aramanın hatası gibi gösterirdi.
            raise self._fail(f"veri setinde olmayan parça kimliği: {unknown[0]!r}")
        best: dict[str, float] = {}
        for passage_id, score in rows:
            best.setdefault(passage_id, score)  # aynı parça iki kez gelirse üstteki sayılır
        self.repeated += len(best) < len(rows)
        return list(best.items())

    def close(self, force: bool = False) -> None:
        """Köprüyü kapatır. Girdisi biten köprü kendiliğinden durur."""
        if self._log.closed:
            return
        if force:
            self._process.kill()
        try:
            self._process.stdin.close()
        except OSError:
            pass
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        self._reader.join(timeout=10)
        self._process.stdout.close()
        self._log.close()

    def __enter__(self) -> "ExternalSearch":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
