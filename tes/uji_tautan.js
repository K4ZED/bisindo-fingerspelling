// Uji demo lewat tautan tunnel: ukuran HP, kamera palsu TOLL, tanpa cache.
const puppeteer = require('puppeteer-core');
// Folder kerja: berisi uji/kamera.y4m (video kamera palsu) dan tempat hasil uji disimpan.
const S = process.env.TES_KERJA || '/tmp/claude-1000/s/936737919055/scratchpad';
const URL = process.argv[2];
const tidur = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: true, userDataDir: `${S}/profil_tautan`,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${S}/uji/kamera.y4m`, '--no-first-run'],
  });
  const page = await browser.newPage();
  await page.setCacheEnabled(false);
  await page.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  const log = [];
  page.on('pageerror', e => log.push(`pageerror: ${e.message}`));
  page.on('console', m => { if (m.type() === 'error') log.push(`console: ${m.text()}`); });
  page.on('requestfailed', r => log.push(`gagal: ${r.url()} ${r.failure()?.errorText}`));
  const t0 = Date.now();
  await page.goto(URL, { waitUntil: 'networkidle0', timeout: 60000 });
  console.log(`halaman terbuka ${(Date.now() - t0) / 1000}s, isSecureContext=${await page.evaluate(() => isSecureContext)}`);
  const t1 = Date.now();
  await page.tap('#tombol-kamera');
  let lalu = '';
  while (Date.now() - t1 < 40000) {
    const s = await page.evaluate(() => [document.getElementById('layar').dataset.keadaan, document.getElementById('teks').textContent].join(' | '));
    if (s !== lalu) { console.log(`${((Date.now() - t1) / 1000).toFixed(1)}s ${s}`); lalu = s; }
    if (s.startsWith('galat') || s.endsWith('TOLL')) break;
    await tidur(100);
  }
  await page.screenshot({ path: `${S}/shot_tautan_hp.png` });
  console.log('log:', log.length ? log.join('\n') : 'bersih');
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
