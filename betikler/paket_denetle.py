"""Yayımlanacak paketin içine bakar; sorun varsa durur.

    python betikler/paket_denetle.py <paket klasörü> <beklenen sürüm> [--yayin]

Yayımlanan bir sürüm numarası bir daha kullanılamaz, bu yüzden denetim yayından önce yapılır.
`--yayin`, değişiklik notunda "henüz yayımlanmadı" yazıyorsa da durur.
"""

import re
import sys
import tarfile
import zipfile
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
IZINLI = {
    "whl": re.compile(r"rag_dedektifi/|rag_dedektifi-[^/]+\.dist-info/"),
    "gz": re.compile(
        r"(src/rag_dedektifi|tests)/|(README\.md|LICENSE|PKG-INFO|pyproject\.toml|\.gitignore)$"
    ),
}


def icerik(yol: Path) -> dict[str, bytes]:
    if yol.suffix == ".whl":
        with zipfile.ZipFile(yol) as paket:
            return {ad: paket.read(ad) for ad in paket.namelist() if not ad.endswith("/")}
    with tarfile.open(yol) as paket:
        return {
            uye.name.split("/", 1)[1]: paket.extractfile(uye).read()
            for uye in paket.getmembers()
            if uye.isfile()
        }


def bagli_projeler() -> set[str]:
    """Araçta adı geçmemesi gereken dış projeler; kendi ilk yardım asistanımız dışında."""
    adresler = [
        satir
        for desen in ("projeler/*/proje.toml", "sinav/*/aday.toml")
        for yol in KOK.glob(desen)
        for satir in re.findall(r"github\.com/([\w.-]+/[\w.-]+)", yol.read_text(encoding="utf-8"))
    ]
    return {a.removesuffix(".git") for a in adresler if not a.startswith("dildasoftware/")}


def sorunlar(klasor: Path, surum: str, yayin: bool) -> list[str]:
    paketler = sorted([*klasor.glob("*.whl"), *klasor.glob("*.tar.gz")])
    bulunan = []
    if [p.name for p in paketler] != [
        f"rag_dedektifi-{surum}-py3-none-any.whl",
        f"rag_dedektifi-{surum}.tar.gz",
    ]:
        bulunan.append(f"beklenen iki dosya yok: {[p.name for p in paketler]}")
    dis = bagli_projeler()
    if not dis:
        bulunan.append("dış proje listesi boş; denetim bir şey aramıyor")
    for paket in paketler:
        dosyalar = icerik(paket)
        izinli = IZINLI[paket.suffix[1:]]
        bulunan += [
            f"{paket.name}: beklenmeyen dosya {ad}" for ad in dosyalar if not izinli.match(ad)
        ]
        for ad, veri in dosyalar.items():
            # README bağlı projelere bilerek bağlantı veriyor; METADATA ve PKG-INFO onun kopyası.
            if ad.endswith(("README.md", "METADATA", "PKG-INFO")):
                continue
            metin = veri.decode("utf-8")
            bulunan += [f"{paket.name}: {ad} içinde dış proje: {d}" for d in dis if d in metin]
    benioku = (KOK / "README.md").read_text(encoding="utf-8")
    # PyPI sayfasında depoya göreli bağlantılar açılmaz.
    bulunan += [
        f"README'de göreli bağlantı: {b}"
        for b in re.findall(r"\]\((?!https?://|#)([^)]+)\)", benioku)
    ]
    notlar = (KOK / "CHANGELOG.md").read_text(encoding="utf-8")
    baslik = re.search(rf"^## {re.escape(surum)}\b.*$", notlar, re.M)
    if not baslik:
        bulunan.append(f"CHANGELOG.md içinde {surum} yok")
    elif yayin and "yayımlanmadı" in baslik[0]:
        bulunan.append(f"CHANGELOG.md hâlâ şöyle diyor: {baslik[0]}")
    return bulunan


if __name__ == "__main__":
    if hatalar := sorunlar(Path(sys.argv[1]), sys.argv[2], "--yayin" in sys.argv):
        sys.exit("HATA paket yayına uygun değil:\n" + "\n".join(f"- {h}" for h in hatalar))
    print("Paket yayına uygun.")
