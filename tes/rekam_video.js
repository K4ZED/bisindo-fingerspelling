// Rekam video demo (kamera palsu TOLL) untuk ditunjukkan ke user.
const puppeteer = require('puppeteer-core');
const fs = require('fs');
// Folder kerja: berisi uji/kamera.y4m (video kamera palsu) dan tempat hasil uji disimpan.
const S = process.env.TES_KERJA || '/tmp/claude-1000/s/936737919055/scratchpad';
const tidur = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: true, userDataDir: `${S}/profil`,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${S}/uji/kamera.y4m`, '--no-first-run'],
  });
  const page = await browser.newPage();
  await page.setCacheEnabled(false);
  await page.setViewport({ width: 1280, height: 720 });
  await page.goto('http://localhost:8765/', { waitUntil: 'networkidle0' });
  await page.evaluate(() => {
    const p = document.querySelector('.panggung');
    window.scrollTo(0, p.getBoundingClientRect().top + scrollY - 20);
  });
  await tidur(300);

  const rec = await page.screencast({ path: `${S}/video/mentah.webm` });
  const t0 = Date.now();
  const ev = [];
  const tanda = (k, v) => ev.push({ t: (Date.now() - t0) / 1000, k, v });
  const baca = () => page.evaluate(() => ({
    layar: document.getElementById('layar').dataset.keadaan,
    teks: document.getElementById('teks').textContent,
    atas: Math.round(document.getElementById('teks').getBoundingClientRect().top + scrollY),
  }));

  await tidur(3000);
  tanda('klik');
  await page.click('#tombol-kamera');
  let lalu = {};
  const tinggi = new Set();
  let tSelesai = null;
  while (Date.now() - t0 < 45000) {
    const s = await baca();
    if (s.layar !== lalu.layar) tanda('layar', s.layar);
    if (s.teks !== lalu.teks) tanda('teks', s.teks);
    tinggi.add(s.atas);
    lalu = s;
    if (s.layar === 'galat') break;
    if (s.teks === 'TOLL' && tSelesai === null) tSelesai = Date.now();
    if (tSelesai && Date.now() - tSelesai > 3500) break;
    await tidur(80);
  }
  tanda('akhir');
  await rec.stop();
  fs.writeFileSync(`${S}/video/kejadian.json`, JSON.stringify(ev, null, 1));
  console.log(ev.map(e => `${e.t.toFixed(2)} ${e.k} ${e.v ?? ''}`).join('\n'));
  console.log('posisi kotak Teks:', [...tinggi].join(', '));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
