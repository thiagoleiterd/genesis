#!/usr/bin/env node
// Renderiza um arquivo .excalidraw para SVG (versionado) e PNG (revisão visual, em .cache/).
// Uso: node scripts/render_diagram.mjs <arquivo.excalidraw> [--png <saida.png>] [--svg <saida.svg>]
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';
import puppeteer from 'puppeteer-core';

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, '..');
const fontsDir = path.join(here, 'node_modules/@excalidraw/excalidraw/dist/prod/fonts');
const chromePath = process.env.CHROME_PATH || '/usr/bin/google-chrome';

function parseArgs(argv) {
  const args = { input: null, png: null, svg: null };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--png') args.png = argv[++i];
    else if (argv[i] === '--svg') args.svg = argv[++i];
    else if (!args.input) args.input = argv[i];
  }
  if (!args.input) {
    console.error('Uso: render_diagram.mjs <arquivo.excalidraw> [--png saida.png] [--svg saida.svg]');
    process.exit(2);
  }
  const base = args.input.replace(/\.excalidraw$/, '');
  args.svg ||= `${base}.svg`;
  if (!args.png) {
    const rel = path.relative(repoRoot, path.resolve(base));
    args.png = path.join(repoRoot, '.cache', `${rel.replace(/[\\/]/g, '__')}.png`);
  }
  return args;
}

async function bundle() {
  const result = await build({
    entryPoints: [path.join(here, 'render_entry.js')],
    bundle: true,
    write: false,
    format: 'iife',
    platform: 'browser',
    define: { 'process.env.NODE_ENV': '"production"', 'process.env.IS_PREACT': '"false"' },
    logLevel: 'error',
  });
  return result.outputFiles[0].text;
}

function startServer(bundleJs) {
  const html = `<!doctype html><html><head><meta charset="utf-8"><script>window.EXCALIDRAW_ASSET_PATH='/assets/';</script></head><body></body></html>`;
  const server = createServer(async (req, res) => {
    const url = decodeURIComponent(req.url.split('?')[0]);
    if (url === '/') {
      res.setHeader('content-type', 'text/html');
      res.end(html);
    } else if (url === '/bundle.js') {
      res.setHeader('content-type', 'text/javascript');
      res.end(bundleJs);
    } else if (url.startsWith('/assets/fonts/')) {
      const file = path.join(fontsDir, url.replace('/assets/fonts/', ''));
      if (!file.startsWith(fontsDir) || !existsSync(file)) {
        res.statusCode = 404;
        res.end();
        return;
      }
      res.setHeader('access-control-allow-origin', '*');
      res.end(await readFile(file));
    } else {
      res.statusCode = 404;
      res.end();
    }
  });
  return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const scene = JSON.parse(await readFile(args.input, 'utf8'));
  if (!existsSync(chromePath)) {
    console.error(`Chrome não encontrado em ${chromePath}. Defina CHROME_PATH.`);
    process.exit(3);
  }
  const server = await startServer(await bundle());
  const port = server.address().port;
  const browser = await puppeteer.launch({
    executablePath: chromePath,
    headless: true,
    args: ['--no-sandbox', '--disable-gpu'],
  });
  try {
    const page = await browser.newPage();
    page.on('pageerror', (err) => console.error('pageerror:', err.message));
    await page.goto(`http://127.0.0.1:${port}/`);
    await page.addScriptTag({ url: `http://127.0.0.1:${port}/bundle.js` });
    const svgText = await page.evaluate(async (s) => window.renderScene(s), scene);
    await mkdir(path.dirname(path.resolve(args.svg)), { recursive: true });
    await writeFile(args.svg, `${svgText}\n`);

    await page.setContent(`<body style="margin:0;background:#fff">${svgText}</body>`);
    const el = await page.$('svg');
    const box = await el.boundingBox();
    await page.setViewport({
      width: Math.ceil(box.width),
      height: Math.ceil(box.height),
      deviceScaleFactor: 2,
    });
    await mkdir(path.dirname(path.resolve(args.png)), { recursive: true });
    await (await page.$('svg')).screenshot({ path: args.png });
    console.log(`svg: ${path.relative(process.cwd(), args.svg)}`);
    console.log(`png: ${path.relative(process.cwd(), args.png)}`);
  } finally {
    await browser.close();
    server.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
