// Uji alur utama: kamera palsu (video TOLL) -> huruf terbaca -> teks.
const puppeteer = require('puppeteer-core');
// Folder kerja: berisi uji/kamera.y4m (video kamera palsu) dan tempat hasil uji disimpan.
const S = process.env.TES_KERJA || '/tmp/claude-1000/s/936737919055/scratchpad';
const URL = 'http://localhost:8765/';
const tidur = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: true, userDataDir: `${S}/profil`,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${S}/uji/kamera.y4m`, '--no-first-run'],
  });
  await browser.defaultBrowserContext().overridePermissions('http://localhost:8765', ['clipboard-read', 'clipboard-write', 'clipboard-sanitized-write']);
  const page = await browser.newPage();
  await page.setViewport({ width: 1366, height: 900 });
  const log = [];
  page.on('console', m => log.push(`${m.type()}: ${m.text()}`));
  page.on('pageerror', e => log.push(`pageerror: ${e.message}`));
  page.on('requestfailed', r => log.push(`requestfailed: ${r.url()} ${r.failure()?.errorText}`));
  await page.goto(URL, { waitUntil: 'networkidle0' });
  await page.screenshot({ path: `${S}/shot_1_diam.png` });

  const keadaan = () => page.evaluate(() => {
    const q = id => document.getElementById(id);
    return {
      layar: q('layar').dataset.keadaan, judul: q('layar-judul').textContent, isi: q('layar-isi').textContent,
      huruf: q('huruf').textContent, teks: q('teks').textContent, petunjuk: q('petunjuk').textContent,
      tahan: document.querySelector('.tahan').getAttribute('aria-valuenow'),
      kand: [...q('kandidat').children].map(li => li.textContent).join(' | '),
      fokus: document.activeElement?.id,
    };
  });

  const t0 = Date.now();
  await page.click('#tombol-kamera');
  let terakhir = '', tJalan = null, sudahFoto = false;
  const garis = [];
  while (Date.now() - t0 < 60000) {
    const s = await keadaan();
    const kunci = JSON.stringify([s.layar, s.judul, s.isi, s.huruf, s.teks, s.petunjuk]);
    if (kunci !== terakhir) {
      garis.push(`${((Date.now() - t0) / 1000).toFixed(1)}s ${kunci} tahan=${s.tahan} kand=[${s.kand}]`);
      terakhir = kunci;
    }
    if (s.layar === 'jalan' && tJalan === null) { tJalan = Date.now(); garis.push(`fokus setelah jalan: ${s.fokus}`); }
    if (!sudahFoto && s.teks === 'TO' && s.huruf === 'L') { await page.screenshot({ path: `${S}/shot_2_jalan.png` }); sudahFoto = true; }
    if (s.layar === 'galat') break;
    if (tJalan && Date.now() - tJalan > 16500) break;
    await tidur(120);
  }
  console.log(garis.join('\n'));
  console.log('--- log browser ---\n' + log.join('\n'));
  await page.screenshot({ path: `${S}/shot_3_akhir.png` });
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
