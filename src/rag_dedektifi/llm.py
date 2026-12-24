"""Ollama ile konuşur. Ajan yalnızca `Ask` türünü bilir; testlerde yerine sahte model geçer."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass


class LLMError(RuntimeError):
    """Modele ulaşılamadı veya model isteği reddetti."""


CONTEXT_TOKENS = 8192
REPLY_TOKENS = 700
THINKING_TOKENS = 4000  # Düşünme açıksa cevaptan önce harcanabilecek ek pay.


@dataclass(frozen=True)
class Reply:
    text: str
    truncated: bool = False
    prompt_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0


# (sistem mesajı, durum, JSON şeması, sıcaklık): sıcaklık 0 ise model hep en olası cevabı verir.
Ask = Callable[[str, str, dict, float], Reply]


class Ollama:
    def __init__(
        self, model: str, seed: int, url: str = "http://127.0.0.1:11434", think: bool = False
    ) -> None:
        self.model = model
        self._think = think
        self._seed = seed
        self._url = url.rstrip("/")
        # Yerel adrese giderken sistemdeki vekil sunucu (proxy) ayarları kullanılmaz.
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _request(self, path: str, body: dict | None = None) -> dict:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self._url + path, data=data, headers={"Content-Type": "application/json"}
        )
        try:
            with self._opener.open(request, timeout=900) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise LLMError(f"Ollama {error.code} döndürdü: {detail}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            raise LLMError(f"Ollama'ya ulaşılamadı ({self._url}): {error}") from error

    def describe(self) -> dict[str, str]:
        """Sonuçla birlikte kaydedilecek sürüm bilgisi; model yüklü değilse hata verir."""
        models = {row["name"]: row["digest"] for row in self._request("/api/tags")["models"]}
        if self.model not in models:
            raise LLMError(f"'{self.model}' yüklü değil. Yüklü olanlar: {', '.join(models)}")
        version = self._request("/api/version")["version"]
        return {"model": self.model, "digest": models[self.model], "ollama": version}

    def __call__(self, system: str, state: str, schema: dict, temperature: float) -> Reply:
        limit = REPLY_TOKENS + (THINKING_TOKENS if self._think else 0)
        answer = self._request(
            "/api/chat",
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": state},
                ],
                "format": schema,
                "stream": False,
                "think": self._think,
                "options": {
                    "temperature": temperature,
                    "seed": self._seed,
                    "num_ctx": CONTEXT_TOKENS,
                    "num_predict": limit,
                },
            },
        )
        # Ollama sığmayan metnin başını sessizce atar; o zaman model kuralları görmez.
        if answer.get("prompt_eval_count", 0) + limit > CONTEXT_TOKENS:
            raise LLMError("durum metni modelin bağlamına sığmıyor")
        return Reply(
            text=answer["message"]["content"],
            truncated=answer.get("done_reason") == "length",
            prompt_tokens=answer.get("prompt_eval_count", 0),
            output_tokens=answer.get("eval_count", 0),
            seconds=answer.get("total_duration", 0) / 1e9,
        )
