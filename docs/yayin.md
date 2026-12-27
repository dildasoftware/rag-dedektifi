# Yayımlama

Yayımlanan bir sürüm numarası, silinse bile bir daha kullanılamaz. Bu yüzden sıra şudur: prova,
deneme deposu (TestPyPI), asıl depo (PyPI). Her yayın Dilara'nın onayını ister.

## Bir kez yapılacak ayar (yalnızca Dilara yapabilir)

1. [test.pypi.org](https://test.pypi.org) ve [pypi.org](https://pypi.org) sitelerinde ayrı ayrı hesap
   açın, iki adımlı doğrulamayı etkinleştirin. **Parolayı ya da kurtarma kodlarını kimseye, bu depoya
   ya da bir sohbete yazmayın.**
2. Her iki sitede hesap menüsündeki "Publishing" sayfasında GitHub için yeni bir yayımcı ekleyin:

   | Alan | Değer |
   |---|---|
   | Proje adı | `rag-dedektifi` |
   | Depo sahibi | `dildasoftware` |
   | Depo adı | `rag-dedektifi` |
   | İş akışı dosyası | `yayin.yml` |
   | Ortam (environment) | TestPyPI'da `testpypi`, PyPI'da `pypi` |

3. GitHub'da Settings → Environments altında `pypi` ortamını açın ve kendinizi "Required reviewers"
   olarak ekleyin. Böylece asıl yayın, siz GitHub'da onaylamadan başlamaz.

Bu ayar proje adını ayırmaz; ad, ilk yayında alınır
([PyPI belgesi](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)).

## Her yayında

1. `pyproject.toml` içindeki sürüm ve [CHANGELOG.md](../CHANGELOG.md) güncellenir.
2. Actions → Yayın → `prova`: testler çalışır, paket yapılır ve içi denetlenir; yayımlanmaz.
3. `testpypi`: deneme deposunda yayımlanır, oradan Windows ve Linux'a kurulup denenir.
4. CHANGELOG'daki "henüz yayımlanmadı" notu kaldırılır; kalırsa `pypi` seçeneği durur.
5. `pypi`: asıl yayın. Ardından README'deki kurulum komutu `uv tool install rag-dedektifi` olur.

Bozuk bir sürüm düzeltilemez: PyPI'da "yank" ile geri çekilir ve yeni numarayla yayımlanır.
