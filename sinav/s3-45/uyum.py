"""Buradaki gömme modeli, depodaki hazır dizinle aynı vektörü üretiyor mu? Soru kullanmaz."""

import sqlite3
import sys

sys.path.insert(0, "src")

import numpy as np  # noqa: E402
import sqlite_vec  # noqa: E402
from frag.config import RunConfig  # noqa: E402
from frag.runtime.foundry import FoundryRuntime  # noqa: E402

depo = sqlite3.connect("file:data/index/bogazici.db?mode=ro&immutable=1", uri=True)
depo.enable_load_extension(True)
sqlite_vec.load(depo)
satirlar = depo.execute(
    "SELECT text, embedding FROM chunks c JOIN chunk_vec v ON v.chunk_rowid = c.rowid"
    " ORDER BY c.rowid LIMIT 16"
).fetchall()
calisan = FoundryRuntime(RunConfig().runtime)
yeni = calisan.embed([metin for metin, _ in satirlar])
print(calisan.ensure_model(RunConfig().runtime.embedding_model).describe())
kosinus = [
    float(y @ np.frombuffer(e, np.float32)) for y, (_, e) in zip(yeni, satirlar, strict=True)
]
print("dizinle kosinüs: en az", round(min(kosinus), 4), "ortalama", round(sum(kosinus) / 16, 4))
if min(kosinus) < 0.95:
    raise SystemExit("Model, hazır dizinle uyuşmuyor.")
