"""Madde vektörlerini projedeki gibi (02_qlora_egitim.py) bir kez hesaplayıp dosyaya kaydeder."""

import arama
import numpy as np

vektorler = arama.gomucu().encode(
    [arama.madde_belgesi(m) for m in arama.maddeler().values()],
    batch_size=32,
    normalize_embeddings=True,
)
np.save("madde_vektorleri.npy", vektorler.astype(np.float16))
print("vektörler kaydedildi:", vektorler.shape)
