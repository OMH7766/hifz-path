// Hifz Path smoke test: run from the repository root with   node tests/smoke.js
// Needs Playwright with Chromium (require('playwright')). Prints PASS/FAIL lines and exits 1 on any failure.
// Set SKIP_SERVER=1 to skip the live tajweed server check.
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');

const ROOT = path.resolve(__dirname, '..'), DOCS = path.join(ROOT, 'docs'), PORT = 8899, URL = `http://localhost:${PORT}/`;
let failures = 0;
const ok = (cond, label, extra = '') => { console.log(`${cond ? 'PASS' : 'FAIL'}  ${label}${extra ? '  (' + extra + ')' : ''}`); if (!cond) failures++; };

function checkData() {
  const html = fs.readFileSync(path.join(DOCS, 'index.html'), 'utf8');
  const idx = JSON.parse(html.match(/<script id="quran-index" type="application\/json">(.*?)<\/script>/s)[1]);
  const times = JSON.parse(html.match(/<script id="audio-times" type="application\/json">(.*?)<\/script>/s)[1]);
  ok(idx.length === 114, 'index lists 114 surahs');
  let total = 0, bad = [];
  for (const row of idx) {
    const vs = JSON.parse(fs.readFileSync(path.join(DOCS, 's', row[0] + '.json'), 'utf8'));
    total += vs.length;
    if (vs.length !== row[4]) bad.push(`${row[0]}: ${vs.length} ayah, index says ${row[4]}`);
    vs.forEach((v, i) => { if (!v[0] || !v[1] || !v[2]) bad.push(`${row[0]}:${i + 1} missing a field`); });
    for (const lang of ['es', 'fr', 'ar']) {
      const m = JSON.parse(fs.readFileSync(path.join(DOCS, 'm', lang, row[0] + '.json'), 'utf8'));
      if (m.length !== vs.length || m.some(x => !x[0])) bad.push(`${row[0]}: ${lang} meanings incomplete`);
    }
  }
  ok(total === 6236, 'all 6236 ayah present', String(total));
  ok(bad.length === 0, 'every ayah has Arabic, transliteration, English, and Spanish/French/Arabic meanings', bad.slice(0, 3).join('; '));
  const audioBad = Object.entries(times).filter(([id, t]) => t.length - 1 !== idx[id - 1][4] || !fs.existsSync(path.join(DOCS, 'audio', id + '.mp3')));
  ok(audioBad.length === 0, `audio timings and files for ${Object.keys(times).length} surahs`, audioBad.map(a => a[0]).join(','));
}

async function checkApp(browser, locale) {
  const tag = locale.slice(0, 2);
  const page = await browser.newPage({ viewport: { width: 390, height: 844 }, locale });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  await page.route('**/gc.zgo.at/**', r => r.fulfill({ contentType: 'application/javascript', body: 'window.goatcounter={count(){}}' })); // never send test visits to the real counter
  await page.route('**/www.gstatic.com/**', r => r.fulfill({ contentType: 'application/javascript', body: '' })); // test without Firebase: guest mode must work without it
  await page.route('**/config.js', r => r.fulfill({ contentType: 'application/javascript', body: 'window.HIFZ_CONFIG={tajweedApi:""}' }));
  await page.goto(URL); await page.waitForTimeout(800);
  ok(await page.evaluate(() => st.lang) === tag, `[${tag}] starts in the phone's language`);
  ok(await page.isVisible('.lang-pick') && await page.evaluate(() => document.querySelector('.lang-opt[aria-checked="true"]').dataset.l) === tag, `[${tag}] first screen: choose a language, phone's language preselected`);
  await page.click('.lang-opt[data-l="fr"]'); await page.waitForTimeout(300);
  ok(await page.evaluate(() => st.lang) === 'fr' && (await page.textContent('#au-lang-go')).includes('Continuer'), `[${tag}] tapping a language switches the screen to it`);
  await page.click(`.lang-opt[data-l="${tag}"]`); await page.waitForTimeout(300); await page.click('#au-lang-go'); await page.waitForTimeout(200);
  ok(await page.isVisible('#auth'), `[${tag}] login screen opens on first launch`);
  await page.click('#au-guest'); await page.waitForTimeout(500);
  ok(!(await page.isVisible('#auth')) && await page.evaluate(() => st.authChoice === 'guest'), `[${tag}] "continue without an account" works`);
  ok(await page.isVisible('#tour'), `[${tag}] introduction tour opens on first launch`);
  let steps = 0;
  while (await page.isVisible('#tour') && steps < 20) { await page.click('#tour-next'); steps++; await page.waitForTimeout(120); }
  ok(steps === 12 && await page.evaluate(() => st.tourDone), `[${tag}] tour walks through all 12 steps and is remembered`, `${steps} steps`);
  for (const v of ['review', 'library', 'progress', 'path']) { await page.click(`[data-v=${v}]`); await page.waitForTimeout(150); }
  ok(!(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)), `[${tag}] no sideways scrolling on a phone`);
  if (tag !== 'en') {
    const text = await page.evaluate(() => document.body.innerText);
    const english = text.split('\n').filter(l => /\b(the|your|Tap|Listen|Review|Start|Continue|Settings|memorized|lesson|ayahs?)\b/.test(l) && !/Al-|An-|At-|Ash-|Ad-|Az-|Hifz Path|Saheeh|Encyclopedia|Quran|GoatCounter|QuranHub|obadx|Muaalem|Tanzil|versebyverse/.test(l));
    ok(english.length === 0, `[${tag}] no English left on screen`, english.slice(0, 2).join(' | '));
  }
  ok((await page.evaluate(() => document.documentElement.dir)) === (tag === 'ar' ? 'rtl' : 'ltr'), `[${tag}] text direction is ${tag === 'ar' ? 'right-to-left' : 'left-to-right'}`);
  // a full lesson: Al-Ikhlas, answering whatever is first, checking ourselves on the recite step
  await page.click('.node[data-s="112"][data-c="0"]'); await page.waitForTimeout(1200);
  ok(await page.evaluate(() => !!cur && !cur.a.paused), `[${tag}] new ayah plays automatically`);
  await page.click('#lx-sound'); await page.waitForTimeout(100);
  ok(await page.evaluate(() => st.soundOff && !cur), `[${tag}] mute button in the lesson stops the sound`);
  await page.click('#lx-sound');
  let finished = false;
  for (let k = 0; k < 200 && !finished; k++) {
    if (await page.$('.done-hero')) { finished = true; break; }
    if (await page.$('#yes')) await page.click('#yes');
    else if (await page.$('#go')) await page.click('#go');
    else if (await page.$('#rev')) await page.click('#rev');
    else if (await page.$('.opt')) { await page.click('.opt'); await page.click('#chk'); }
    else { while (await page.$('#chk[disabled]')) await page.click('.bank .tok:not(.used)'); await page.click('#chk'); }
    await page.waitForTimeout(40);
  }
  ok(finished, `[${tag}] a whole lesson can be completed`);
  if (finished) await page.click('#go');
  ok(await page.evaluate(() => st.xp > 0 && Object.keys(st.ayahs).length > 0), `[${tag}] XP and review dates are saved`);
  // seek accuracy: ayah 2 of Al-Ikhlas must start at its own time, not at the start of the file
  await page.evaluate(() => { const b = document.createElement('button'); b.id = 'tst'; b.onclick = () => playRange(112, 1, 1); document.body.prepend(b) });
  await page.click('#tst'); await page.waitForTimeout(700);
  const at = await page.evaluate(() => au.currentTime), start = await page.evaluate(() => AUDIO_TIMES[112][1]);
  ok(at > start && at < start + 1.5, `[${tag}] audio jumps to the right ayah`, `${at.toFixed(2)}s, ayah starts ${start}s`);
  if (tag === 'en') {
    const merged = await page.evaluate(() => mergeProgress(
      { xp: 50, hist: { '2026-12-01': 20 }, lessons: { '1:0': { d: '2026-12-01' } }, ayahs: { '1:0': { b: 3, d: '2026-12-05' }, '1:1': { b: 2, d: '2026-12-03' } }, track: [1, 114], last: '2026-12-01', streak: 2, recits: { '1:0': 0.5 } },
      { xp: 80, hist: { '2026-11-30': 30, '2026-12-01': 10 }, lessons: { '112:0': { d: '2026-11-30' } }, ayahs: { '1:0': { b: 2, d: '2026-12-02' }, '112:0': { b: 4, d: '2026-12-10' } }, track: [1, 112], last: '2026-11-30', streak: 5, recits: { '1:0': 0.9 } }));
    ok(merged.xp === 80 && merged.hist['2026-12-01'] === 20 && merged.hist['2026-11-30'] === 30 && merged.lessons['1:0'] && merged.lessons['112:0']
       && merged.ayahs['1:0'].b === 3 && merged.ayahs['112:0'] && merged.ayahs['1:1'] && merged.track.join() === '1,112,114' && merged.last === '2026-12-01' && merged.recits['1:0'] === 0.9,
       '[en] merging two devices keeps everything learned on both');
  }
  const other = tag === 'en' ? 'fr' : 'en';
  await page.click('#c-lang'); await page.click(`#lang-menu [data-l=${other}]`); await page.waitForTimeout(400);
  ok(await page.evaluate(() => st.lang) === other, `[${tag}] language menu switches language`);
  ok(errors.length === 0, `[${tag}] no JavaScript errors`, errors.slice(0, 3).join(' | '));
  await page.close();
}

async function checkServer() {
  const cfg = fs.readFileSync(path.join(DOCS, 'config.js'), 'utf8').match(/tajweedApi:\s*"([^"]*)"/)[1];
  if (!cfg) { ok(true, 'tajweed server not configured, skipped'); return; }
  // cut Al-Ikhlas ayah 1 out of the surah audio and send it as a recitation
  const html = fs.readFileSync(path.join(DOCS, 'index.html'), 'utf8');
  const t = JSON.parse(html.match(/<script id="audio-times" type="application\/json">(.*?)<\/script>/s)[1])['112'];
  const clip = path.join(os.tmpdir(), 'hifz-112-1.mp3');
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(DOCS, 'audio', '112.mp3'), '-ss', String(t[0]), '-to', String(t[1]), clip]);
  const post = async (lang) => {
    const fd = new FormData();
    fd.append('audio', new Blob([fs.readFileSync(clip)], { type: 'audio/mpeg' }), 'r.mp3'); fd.append('surah', '112'); fd.append('ayah', '1'); fd.append('lang', lang);
    const r = await fetch(cfg + '/check', { method: 'POST', body: fd, signal: AbortSignal.timeout(180000) });
    return [r.status, await r.json().catch(() => null)];
  };
  try {
    const [status, j] = await post('en');
    ok(status === 200 && j && j.same_ayah && j.issues.length === 0, 'tajweed server: correct recitation comes back clean', `HTTP ${status}, ${j ? j.issues.length + ' issues' : 'no JSON'}`);
    const [s2, wrong] = await (async () => { const fd = new FormData();
      fd.append('audio', new Blob([fs.readFileSync(clip)], { type: 'audio/mpeg' }), 'r.mp3'); fd.append('surah', '112'); fd.append('ayah', '2'); fd.append('lang', 'es');
      const r = await fetch(cfg + '/check', { method: 'POST', body: fd, signal: AbortSignal.timeout(180000) }); return [r.status, await r.json().catch(() => null)]; })();
    ok(s2 === 200 && wrong && !wrong.same_ayah && /Estas correcciones/.test(wrong.notice || ''), 'tajweed server: wrong ayah is caught, answer in Spanish', `HTTP ${s2}, same_ayah=${wrong && wrong.same_ayah}`);
  } catch (e) { ok(false, 'tajweed server reachable', e.message); }
}

(async () => {
  checkData();
  const server = spawn('node', [path.join(__dirname, 'serve.js'), DOCS, String(PORT)], { stdio: 'ignore' });
  await new Promise(r => setTimeout(r, 800));
  const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  try { for (const loc of ['en-US', 'es-ES', 'fr-FR', 'ar-SA']) await checkApp(browser, loc); }
  catch (e) { ok(false, 'browser test ran to the end', e.message.split('\n')[0]); }
  await browser.close(); server.kill();
  if (!process.env.SKIP_SERVER) await checkServer();
  console.log(failures ? `\n${failures} check(s) FAILED` : '\nAll checks passed');
  process.exit(failures ? 1 : 0);
})();
