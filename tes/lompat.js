// Cek posisi kotak Teks tetap selama kamera jalan, di beberapa lebar.
const puppeteer = require('puppeteer-core');
// Folder kerja: berisi uji/kamera.y4m (video kamera palsu) dan tempat hasil uji disimpan.
const S = process.env.TES_KERJA || '/tmp/claude-1000/s/936737919055/scratchpad';
const tidur = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: true, userDataDir: `${S}/profil`,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${S}/uji/kamera.y4m`, '--no-first-run'],
  });
  for (const [w, h] of [[375, 812], [768, 1024], [1440, 900]]) {
    const page = await browser.newPage();
    await page.setCacheEnabled(false);
    await page.setViewport({ width: w, height: h });
    await page.goto('http://localhost:8765/', { waitUntil: 'networkidle0' });
    await page.click('#tombol-kamera');
    const pos = new Set(); const kand = new Set();
    const t0 = Date.now();
    while (Date.now() - t0 < 9000) {
      const s = await page.evaluate(() => ({
        atas: Math.round(document.getElementById('teks').getBoundingClientRect().top + scrollY),
        n: document.querySelector('#kandidat .kosong') ? 'kosong' : 'isi',
        sw: document.documentElement.scrollWidth,
      }));
      pos.add(s.atas); kand.add(s.n + (s.sw > w ? ' MELUBER' : ''));
      await tidur(60);
    }
    console.log(`${w}px: posisi Teks ${[...pos].join(', ')} | keadaan tebakan: ${[...kand].join(', ')}`);
    await page.close();
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
