# Projenin kendi TypeScript kodu (src/search.ts) çağrılıyor: e5 en yakın 40 satırı bulur, mmarco
# yeniden sıralar, kullanıcıya ilk 5 madde gösterilir. Parça, projenin gösterdiği bütün maddedir.
import json
import subprocess
import sys
from functools import cache
from pathlib import Path

KOPRU = """
import { createInterface } from "node:readline";
const kok = process.cwd();
const { articles } = await import(`file://${kok}/src/corpus.ts`);
const yaz = (x) => process.stdout.write(JSON.stringify(x) + "\\n");
yaz(articles.map((a) => [a.id, `${a.heading}\\n${a.text}`]));
let hazir;
for await (const satir of createInterface({ input: process.stdin })) {
  const { search } = await import(`file://${kok}/src/search.ts`);
  const { models } = await import(`file://${kok}/src/models.ts`);
  hazir ??= await models();
  const bulunan = await search(JSON.parse(satir), hazir);
  yaz(bulunan.map((b) => [b.article.id, b.score]));
}
"""


@cache
def kopru():
    dugum = Path(sys.executable).parent / "node"
    surec = subprocess.Popen(
        [str(dugum), "--input-type=module", "-e", KOPRU],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    return surec, dict(json.loads(surec.stdout.readline()))


def parcalar():
    return kopru()[1]


def ara(soru, limit):
    surec, _ = kopru()
    surec.stdin.write(json.dumps(soru) + "\n")
    surec.stdin.flush()
    satir = surec.stdout.readline()
    if not satir:
        raise RuntimeError("projenin araması durdu")
    return [tuple(s) for s in json.loads(satir)][:limit]
