// Desenha as artes (legenda, gancho, cartelas, thumbs) a partir de HTML, no Chrome sem janela.
// Várias páginas em paralelo, então centenas de quadros de legenda saem em segundos.
// PNG sai com fundo transparente, para o ffmpeg sobrepor no vídeo.
//
// uso: node render/artes.mjs lote.json
// lote.json = {css, fontes:[{familia,peso,arquivo}], itens:[{html, largura, altura, saida, qualidade?}]}
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { dirname } from "node:path";
import { pathToFileURL } from "node:url";
import { availableParallelism } from "node:os";
import puppeteer from "puppeteer-core";

const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const arqLote = process.argv[2];
const lote = JSON.parse(await readFile(arqLote, "utf8"));

const faces = (lote.fontes || [])
  .map(f => `@font-face{font-family:"${f.familia}";font-weight:${f.peso};src:url("${pathToFileURL(f.arquivo).href}") format("woff2");}`)
  .join("");
const base = `<!doctype html><html><head><meta charset="utf-8"><style>${faces}${lote.css || ""}</style></head>
<body><div id="raiz"></div></body></html>`;
// a página mora num arquivo local para as fontes, fotos e logo (file://) carregarem
const pagina = arqLote.replace(/\.json$/, "") + ".html";
await writeFile(pagina, base);

async function desenhar(page, item, estado) {
  if (item.largura !== estado.w || item.altura !== estado.h) {
    await page.setViewport({ width: item.largura, height: item.altura, deviceScaleFactor: 1 });
    estado.w = item.largura; estado.h = item.altura;
  }
  await page.evaluate(async (html, w, h) => {
    const r = document.getElementById("raiz");
    r.style.width = w + "px"; r.style.height = h + "px";
    r.innerHTML = html;
    await document.fonts.ready;
    await Promise.all([...r.querySelectorAll("img")].map(i => i.complete ? 0 : new Promise(ok => { i.onload = i.onerror = ok; })));
    // texto que não cabe encolhe até caber, nunca vaza da caixa
    for (const el of r.querySelectorAll("[data-caber]")) {
      let fs = parseFloat(getComputedStyle(el).fontSize);
      const min = parseFloat(el.dataset.caber) || 20;
      // acento e descendente passam um pouco da linha, isso não conta como vazar
      const vaza = () => el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + fs * 0.35;
      while (vaza() && fs > min) { fs -= 2; el.style.fontSize = fs + "px"; }
    }
  }, item.html, item.largura, item.altura);
  await mkdir(dirname(item.saida), { recursive: true });
  const jpg = item.saida.toLowerCase().endsWith(".jpg");
  await page.screenshot({
    path: item.saida, type: jpg ? "jpeg" : "png", quality: jpg ? (item.qualidade || 90) : undefined,
    omitBackground: !jpg, clip: { x: 0, y: 0, width: item.largura, height: item.altura },
  });
}

const browser = await puppeteer.launch({
  executablePath: CHROME, headless: true,
  args: ["--allow-file-access-from-files", "--hide-scrollbars", "--force-color-profile=srgb"],
});
try {
  const n = Math.max(1, Math.min(6, Math.floor(availableParallelism() / 2), Math.ceil(lote.itens.length / 20)));
  let proximo = 0;
  await Promise.all(Array.from({ length: n }, async () => {
    const page = await browser.newPage();
    await page.goto(pathToFileURL(pagina).href, { waitUntil: "load" });
    const estado = { w: 0, h: 0 };
    while (proximo < lote.itens.length) {
      const item = lote.itens[proximo++];
      await desenhar(page, item, estado);
    }
  }));
} finally {
  await browser.close();
}
