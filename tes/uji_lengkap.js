// Klik satu per satu semua kontrol, keadaan galat, keyboard, dan lebar layar.
const puppeteer = require('puppeteer-core');
const fs = require('fs');
// Folder kerja: berisi uji/kamera.y4m (video kamera palsu) dan tempat hasil uji disimpan.
const S = process.env.TES_KERJA || '/tmp/claude-1000/s/936737919055/scratchpad';
const URL = 'http://localhost:8765/';
const tidur = ms => new Promise(r => setTimeout(r, ms));
const hasil = [];
const catat = (nama, lulus, bukti) => hasil.push(`${lulus ? 'LULUS' : 'GAGAL'}  ${nama}: ${bukti}`);

async function bukaBrowser() {
  return puppeteer.launch({
    executablePath: '/usr/bin/google-chrome', headless: true, userDataDir: `${S}/profil`,
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
      `--use-file-for-fake-video-capture=${S}/uji/kamera.y4m`, '--no-first-run'],
  });
}
const teksDari = (page, sel) => page.$eval(sel, n => n.textContent);
async function tunggu(page, fn, arg, ms = 30000) {
  await page.waitForFunction(fn, { timeout: ms, polling: 100 }, arg);
}

(async () => {
  const browser = await bukaBrowser();
  await browser.defaultBrowserContext().overridePermissions('http://localhost:8765', ['clipboard-read', 'clipboard-write', 'clipboard-sanitized-write']);
  const page = await browser.newPage();
  await page.setCacheEnabled(false);
  await page.setViewport({ width: 1366, height: 900 });
  const galatKonsol = [];
  page.on('console', m => { if (m.type() === 'error' && !m.text().includes('XNNPACK')) galatKonsol.push(m.text()); });
  page.on('pageerror', e => galatKonsol.push(`pageerror: ${e.message}`));
  const unduhan = `${S}/unduhan`;
  fs.rmSync(unduhan, { recursive: true, force: true });
  fs.mkdirSync(unduhan);
  const cdp = await page.createCDPSession();
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: unduhan });
  await page.goto(URL, { waitUntil: 'networkidle0' });

  // nav
  for (const id of ['cara-pakai', 'batasan', 'cara-kerja', 'rekam']) {
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.click(`nav a[href="#${id}"]`);
    await tidur(150);
    const r = await page.evaluate(i => ({ hash: location.hash, ada: !!document.getElementById(i), y: Math.round(document.getElementById(i).getBoundingClientRect().top) }), id);
    catat(`nav #${id}`, r.hash === `#${id}` && r.ada && r.y >= 0 && r.y < 900 - 100, `hash=${r.hash}, bagian ada=${r.ada}, jarak dari atas=${r.y}px`);
  }
  await page.evaluate(() => { history.replaceState(null, '', '/'); window.scrollTo(0, 0); });

  // tombol teks nonaktif saat kosong, rekam nonaktif sebelum kamera
  const awal = await page.evaluate(() => ['tombol-spasi', 'tombol-hapus', 'tombol-bersih', 'tombol-salin', 'tombol-rekam', 'tombol-unduh', 'tombol-buang'].map(i => `${i}:${document.getElementById(i).disabled}`).join(' '));
  catat('keadaan kosong', !awal.includes(':false'), awal);

  // nyalakan kamera
  const yAwal = await page.evaluate(() => window.scrollY);
  await page.click('#tombol-kamera');
  await tunggu(page, () => document.getElementById('layar').dataset.keadaan === 'jalan');
  const yJalan = await page.evaluate(() => window.scrollY);
  catat('nyalakan kamera', true, `layar jalan, fokus=${await page.evaluate(() => document.activeElement.id)}, scroll ${yAwal} -> ${yJalan}`);
  await tunggu(page, () => document.getElementById('teks').textContent.length >= 2 && !document.getElementById('teks').classList.contains('kosong'));
  await page.screenshot({ path: `${S}/shot_4_jalan_desktop.png` });
  let t = await teksDari(page, '#teks');
  catat('huruf masuk ke teks', t.length >= 2, `teks="${t}"`);

  // tombol teks
  await page.click('#tombol-spasi');
  let t2 = await teksDari(page, '#teks');
  const spasiMati = await page.$eval('#tombol-spasi', b => b.disabled);
  catat('Spasi', t2.endsWith(' ') && spasiMati, `"${t}" -> "${t2}", Spasi nonaktif setelah spasi=${spasiMati}, fokus pindah ke ${await page.evaluate(() => document.activeElement.id)}`);
  await page.click('#tombol-hapus');
  const t3 = await teksDari(page, '#teks');
  catat('Hapus huruf', t3.length === t2.length - 1 || t3.length === t2.length, `"${t2}" -> "${t3}" (huruf baru bisa masuk di antaranya)`);
  await page.click('#tombol-salin');
  await tidur(200);
  const kabar = await teksDari(page, '#kabar-salin');
  const papan = await page.evaluate(() => navigator.clipboard.readText());
  catat('Salin teks', kabar === 'Teks tersalin.' && papan.length > 0, `kabar="${kabar}", isi clipboard="${papan}"`);

  // rekam
  await page.click('#rekam summary');
  await tidur(200);
  const bukaRekam = await page.$eval('#rekam details', d => d.open);
  catat('buka Rekam data uji', bukaRekam, `details.open=${bukaRekam}`);
  await page.select('#rekam-huruf', 'T');
  await page.$eval('#rekam-kode', i => { i.value = ''; });
  await page.type('#rekam-kode', 'uji-1 a');
  await page.click('#tombol-rekam');
  const selamaRekam = await page.evaluate(() => ({ status: document.getElementById('rekam-status').textContent, rekam: document.getElementById('tombol-rekam').disabled, pilih: document.getElementById('rekam-huruf').disabled }));
  await tunggu(page, () => document.getElementById('rekam-status').textContent.startsWith('Huruf T selesai'), null, 40000);
  const sesudah = await page.evaluate(() => ({ status: document.getElementById('rekam-status').textContent, ringkas: document.getElementById('rekam-ringkas').textContent, huruf: document.getElementById('rekam-huruf').value }));
  catat('Rekam 30 bingkai', sesudah.huruf === 'U' && selamaRekam.rekam && selamaRekam.pilih, `selama: "${selamaRekam.status}" (tombol & pilihan dikunci); sesudah: "${sesudah.status}" / "${sesudah.ringkas}" / pilihan=${sesudah.huruf}`);
  await page.click('#tombol-unduh');
  await tidur(1500);
  const berkas = fs.readdirSync(unduhan);
  catat('Unduh CSV', berkas.length === 1 && berkas[0].endsWith('.csv'), `berkas=${berkas.join(',')}`);
  await page.click('#tombol-buang');
  const labelBuang = await teksDari(page, '#tombol-buang');
  const masihAda = await teksDari(page, '#rekam-ringkas');
  await page.click('#tombol-buang');
  const habis = await teksDari(page, '#rekam-ringkas');
  catat('Hapus rekaman (dua klik)', labelBuang === 'Klik lagi untuk menghapus' && masihAda.startsWith('30') && habis === 'Belum ada rekaman.', `klik 1: label="${labelBuang}", data="${masihAda}"; klik 2: "${habis}", fokus=${await page.evaluate(() => document.activeElement.id)}`);

  // matikan dan nyalakan lagi
  await page.click('#tombol-matikan');
  const mati = await page.evaluate(() => ({ k: document.getElementById('layar').dataset.keadaan, j: document.getElementById('layar-judul').textContent, f: document.activeElement.id, teks: document.getElementById('teks').textContent, track: !!document.getElementById('video').srcObject, rekam: document.getElementById('tombol-rekam').disabled }));
  catat('Matikan kamera', mati.k === 'diam' && !mati.track && mati.rekam, `layar=${mati.k} "${mati.j}", fokus=${mati.f}, aliran video dilepas=${!mati.track}, teks tetap="${mati.teks}", Rekam nonaktif=${mati.rekam}`);
  const tUlang = Date.now();
  await page.click('#tombol-kamera');
  await tunggu(page, () => document.getElementById('layar').dataset.keadaan === 'jalan');
  catat('Nyalakan lagi', true, `jalan lagi dalam ${Date.now() - tUlang} ms (model tidak dimuat ulang)`);
  await page.click('#tombol-bersih');
  const bersih = await page.evaluate(() => ({ teks: document.getElementById('teks').textContent, f: document.activeElement.id, mati: ['tombol-hapus', 'tombol-bersih', 'tombol-salin', 'tombol-spasi'].every(i => document.getElementById(i).disabled) }));
  catat('Bersihkan', bersih.mati, `teks="${bersih.teks}", semua tombol teks nonaktif, fokus pindah ke ${bersih.f}`);
  await page.click('#tombol-matikan');

  // kursor dan fokus
  const kursor = await page.evaluate(() => {
    const c = s => getComputedStyle(document.querySelector(s)).cursor;
    return { nav: c('nav a'), kamera: c('#tombol-kamera'), summary: c('#rekam summary'), select: c('#rekam-huruf'), label: c('label[for="rekam-huruf"]'), mati: c('#tombol-hapus'), kaki: c('.kaki a') };
  });
  catat('kursor', kursor.nav === 'pointer' && kursor.kamera === 'pointer' && kursor.summary === 'pointer' && kursor.select === 'pointer' && kursor.mati === 'not-allowed', JSON.stringify(kursor));

  await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
  const urutan = [];
  for (let i = 0; i < 20; i++) {
    await page.keyboard.press('Tab');
    urutan.push(await page.evaluate(() => {
      const a = document.activeElement, g = getComputedStyle(a);
      return `${a.id || a.tagName.toLowerCase()}${a.getAttribute('href') ? '(' + a.getAttribute('href') + ')' : ''}[${g.outlineStyle} ${g.outlineWidth}]`;
    }));
  }
  catat('urutan Tab', urutan.filter(u => !u.startsWith('body')).every(u => u.includes('solid 2px')), urutan.join(' > '));
  await page.focus('#tombol-kamera');
  await page.keyboard.press('Enter');
  await tunggu(page, () => document.getElementById('layar').dataset.keadaan === 'jalan');
  await page.keyboard.press('Space');
  await tidur(300);
  const sp = await page.evaluate(() => document.getElementById('layar').dataset.keadaan);
  catat('keyboard Enter dan Space', sp === 'diam', `Enter di Nyalakan kamera -> jalan; Space di Matikan kamera (fokus otomatis) -> ${sp}`);

  catat('konsol bersih (halaman utama)', galatKonsol.length === 0, galatKonsol.join(' | ') || 'tidak ada galat');
  await page.close();

  // keadaan galat
  const kasus = [
    ['izin ditolak', p => p.evaluateOnNewDocument(() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('ditolak', 'NotAllowedError')); }), 'Izin kamera ditolak'],
    ['kamera tidak ada', p => p.evaluateOnNewDocument(() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('tidak ada', 'NotFoundError')); }), 'Kamera tidak ditemukan'],
    ['kamera dipakai', p => p.evaluateOnNewDocument(() => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException('sibuk', 'NotReadableError')); }), 'Kamera sedang dipakai'],
    ['model gagal', async p => { await p.setRequestInterception(true); p.on('request', r => (r.url().endsWith('model.json') ? r.respond({ status: 404, body: '' }) : r.continue())); }, 'Model gagal dimuat'],
  ];
  for (const [nama, siapkan, harap] of kasus) {
    const p = await browser.newPage();
    await p.setCacheEnabled(false);
    await p.setViewport({ width: 1366, height: 900 });
    await siapkan(p);
    await p.goto(URL, { waitUntil: 'networkidle0' });
    await p.click('#tombol-kamera');
    await tunggu(p, () => document.getElementById('layar').dataset.keadaan === 'galat');
    const g = await p.evaluate(() => ({ j: document.getElementById('layar-judul').textContent, i: document.getElementById('layar-isi').textContent, b: document.getElementById('tombol-kamera').textContent, f: document.activeElement.id }));
    catat(`galat: ${nama}`, g.j === harap && g.b === 'Coba lagi', `"${g.j}. ${g.i}" tombol="${g.b}" fokus=${g.f}`);
    if (nama === 'izin ditolak') await p.screenshot({ path: `${S}/shot_5_galat.png` });
    await p.close();
  }

  // lebar layar
  for (const [w, h] of [[320, 640], [375, 812], [414, 896], [768, 1024], [1024, 768], [1440, 900]]) {
    const p = await browser.newPage();
    await p.setCacheEnabled(false);
    await p.setViewport({ width: w, height: h, isMobile: w < 800, hasTouch: w < 800, deviceScaleFactor: 1 });
    await p.goto(URL, { waitUntil: 'networkidle0' });
    await p.click('#rekam summary');
    const r = await p.evaluate(() => {
      const lebar = document.documentElement.clientWidth;
      const keluar = [...document.querySelectorAll('body *')].filter(n => { const b = n.getBoundingClientRect(); return b.width && (b.right > lebar + 0.5 || b.left < -0.5); }).map(n => n.id || n.className || n.tagName);
      const kecil = [...document.querySelectorAll('button, select, input, summary, nav a')].filter(n => n.offsetParent && n.getBoundingClientRect().height < 44).map(n => n.id || n.textContent.trim());
      return { sw: document.documentElement.scrollWidth, lebar, keluar: [...new Set(keluar)].slice(0, 5), kecil };
    });
    catat(`lebar ${w}px`, r.sw <= r.lebar && !r.keluar.length && !r.kecil.length, `scrollWidth=${r.sw}, viewport=${r.lebar}, elemen keluar=${JSON.stringify(r.keluar)}, target < 44px=${JSON.stringify(r.kecil)}`);
    if (w === 375) {
      await p.evaluate(() => document.querySelector('#rekam details').open = false);
      await p.screenshot({ path: `${S}/shot_6_hp_diam.png`, fullPage: true });
      await p.click('#tombol-kamera');
      await tunggu(p, () => document.getElementById('teks').textContent.length >= 1 && !document.getElementById('teks').classList.contains('kosong'));
      await p.screenshot({ path: `${S}/shot_7_hp_jalan.png` });
    }
    if (w === 768) await p.screenshot({ path: `${S}/shot_8_tablet.png` });
    await p.close();
  }

  console.log(hasil.join('\n'));
  await browser.close();
})().catch(e => { console.log(hasil.join('\n')); console.error(e); process.exit(1); });
