// Projenin kendi hibrit aramasını (lib/retrieval.ts) çağıran köprü.
// Anlaşma: src/rag_dedektifi/external.py. Çalışma klasörü projenin klasörüdür.
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import path from "node:path";
import readline from "node:readline";

// Projenin yazdıkları cevaplara karışmasın.
console.log = console.info = console.debug = console.warn = console.error;

if (!existsSync("node_modules/tsx")) {
  // Projenin sabitlediği sürümler. shell: Windows'ta npm bir .cmd dosyasıdır.
  const sonuc = spawnSync("npm ci --no-audit --no-fund", { shell: true, stdio: ["ignore", 2, 2] });
  if (sonuc.status !== 0) throw new Error("npm ci başarısız");
}

process.env.FOUNDRY_BASE_URL ??= "http://localhost:11434/v1";
process.env.EMBED_MODEL ??= "qwen3-embedding:0.6b";
// Projenin kendi veritabanına dokunulmaz; dizin her açılışta geçici klasörde yeniden kurulur.
const gecici = mkdtempSync(path.join(tmpdir(), "rag-dedektifi-"));
process.env.DB_PATH = path.join(gecici, "arama.db");
process.on("exit", () => {
  try {
    rmSync(gecici, { recursive: true, force: true });
  } catch {
    // Windows açık veritabanı dosyasını silmez; geçici klasörü sistem temizler.
  }
});

// Proje CommonJS düzeninde; TypeScript dosyalarını kendi tsx paketi açar.
const yukle = createRequire(path.resolve("package.json"));
yukle("tsx/cjs/api").register();
const { runIngest } = yukle("./lib/ingest.ts");
const { getTopChunks } = yukle("./lib/retrieval.ts");
await runIngest();

for await (const satir of readline.createInterface({ input: process.stdin })) {
  const { soru, limit } = JSON.parse(satir);
  let cevap;
  try {
    const parcalar = await getTopChunks(soru, limit);
    cevap = { sonuclar: parcalar.map((p) => [`${p.drug}/${p.section}`, p.score]) };
  } catch (hata) {
    cevap = { hata: String(hata) };
  }
  process.stdout.write(JSON.stringify(cevap) + "\n");
}
process.exit(0);
