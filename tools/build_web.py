"""
Builds the standalone web app in docs/ from the Claude prototype source.

Usage: python tools/build_web.py <prototype src.html> <index.json> <audio-times.json>

It swaps the Claude-only features for standard browser ones:
  - progress is kept in localStorage
  - speech recognition uses the browser's Web Speech API (fallback when no tajweed server)
  - recitations are recorded with MediaRecorder and checked by the tajweed server
"""
import re
import sys
from pathlib import Path

src, index_json, times_json = (Path(p).read_text() for p in sys.argv[1:4])
DOCS = Path(__file__).resolve().parent.parent / "docs"


def rep(s, a, b, count=1):
    assert s.count(a) == count, f"expected {count}x: {a[:80]!r} (found {s.count(a)})"
    return s.replace(a, b)


s = src

# ---- 1. Claude-only progress sync -> localStorage only
start = s.index("(async()=>{ // sync progress to the viewer's private store when signed in")
end = s.index("function streakNow()")
s = s[:start] + s[end:]
s = rep(s, "let remote = null, saveTimer = null;", "")
s = rep(s, "  if(remote){clearTimeout(saveTimer);saveTimer=setTimeout(()=>remote.set(JSON.parse(JSON.stringify(st))).catch(()=>{}),600)}\n", "")

# ---- 2. Claude dictation -> Web Speech API with the same small interface
start = s.index("(async()=>{try{\n  if(!window.claude?.use) return;")
end = s.index("function stopDictation()")
s = s[:start] + r"""/* The browser's speech recognition (Chrome, Edge, Safari), wrapped in the small interface the lesson code uses. */
function webSpeech(){
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition; if(!SR) return null;
  const h={}; let rec=null, isActive=false, ended=null, reason='stopped';
  return {
    onPartial(f){h.p=f}, onFinal(f){h.f=f}, onState(f){h.s=f}, active:()=>isActive,
    start(){ return new Promise((res,rej)=>{
      rec=new SR(); rec.lang='ar-SA'; rec.continuous=true; rec.interimResults=true; reason='viewer_stopped'; let started=false;
      rec.onstart=()=>{started=true;isActive=true;h.s&&h.s({state:'listening'});res()};
      rec.onresult=e=>{let interim='';for(let i=e.resultIndex;i<e.results.length;i++){const r=e.results[i];if(r.isFinal)h.f&&h.f({text:' '+r[0].transcript});else interim+=r[0].transcript}h.p&&h.p({text:interim})};
      rec.onerror=e=>{const c=(e.error==='not-allowed'||e.error==='service-not-allowed')?'not_granted':e.error==='language-not-supported'?'unavailable':(e.error==='aborted'||e.error==='no-speech')?'stopped':'upstream_error';reason=c;if(!started)rej({code:c})};
      rec.onend=()=>{isActive=false;h.s&&h.s({state:'idle',reason});if(ended){ended();ended=null}};
      try{rec.start()}catch(err){rej({code:'upstream_error'})}
    })},
    stop(){ return new Promise(res=>{ if(!rec||!isActive){res();return} reason='stopped'; ended=res; rec.stop() }) }
  };
}
(function(){const d=webSpeech(); if(!d) return;
  d.onPartial(e=>dictOn.partial&&dictOn.partial(e.text));
  d.onFinal(e=>dictOn.final&&dictOn.final(e.text));
  d.onState(e=>dictOn.state&&dictOn.state(e));
  dict=d;})();
""" + s[end:]

# ---- 3. Tajweed recording + server check for the recite step
TAJWEED = r"""
/* ---------- tajweed checking: record in the browser, the server's AI model listens ---------- */
const API=((window.HIFZ_CONFIG&&window.HIFZ_CONFIG.tajweedApi)||'').replace(/\/+$/,'');
const AI_NOTICE='Tajweed feedback comes from an AI model and can be wrong. It is an aid, not a replacement for a qualified Quran teacher.';
const canRecord=()=>!!(API&&window.MediaRecorder&&navigator.mediaDevices&&navigator.mediaDevices.getUserMedia);
let curRec=null; // {rec, stream, timer}
function stopRecording(discard){ if(!curRec) return; const c=curRec; curRec=null; clearInterval(c.timer); if(discard) c.rec.onstop=null; try{ if(c.rec.state!=='inactive') c.rec.stop() }catch(e){} c.stream.getTracks().forEach(t=>t.stop()) }
if(API) fetch(API+'/').catch(()=>{}); // wake the checker early; a sleeping free server takes a while to start
async function checkTajweed(blob,s,a){
  const ext=blob.type.includes('mp4')?'m4a':blob.type.includes('ogg')?'ogg':'webm';
  const fd=new FormData(); fd.append('audio',blob,'recitation.'+ext); fd.append('surah',s); fd.append('ayah',a);
  const ctl=new AbortController(), to=setTimeout(()=>ctl.abort(),120000);
  try{
    const r=await fetch(API+'/check',{method:'POST',body:fd,signal:ctl.signal});
    const j=await r.json().catch(()=>null);
    if(!r.ok) throw new Error((j&&typeof j.detail==='string'&&j.detail)||'The tajweed checker could not read that recording. Try again.');
    if(!j||!Array.isArray(j.words)) throw new Error('The tajweed checker sent an answer this app does not understand.');
    return j;
  }catch(e){
    if(e.name==='AbortError') throw new Error('The tajweed checker took too long. Listen back and check yourself this time.');
    if(e instanceof TypeError) throw new Error('The tajweed checker is not reachable right now. Listen back and check yourself this time.');
    throw e;
  }finally{clearTimeout(to)}
}
const arInline=t=>t.replace(/[\u0600-\u06FF][\u0600-\u06FF\u0750-\u077F ]*[\u0600-\u06FF]|[\u0600-\u06FF]/g,m=>`<span class="ari" dir="rtl">${m}</span>`);
function renderRecallTajweed(ex,v){
  const ws=words(v[0]), k=ex.id+':'+ex.a;
  let mode='idle', recURL=null, rplay=false, result=null, revealed=false, t0=0;
  const anum=` <span class="anum">${arNum(ex.a+1)}</span>`;
  const hiddenAyah=`<span class="w">${esc(ws[0])}</span> <span class="w hid">${esc(ws.slice(1).join(' ')||' ')}</span>`+anum;
  const secs=()=>Math.floor((Date.now()-t0)/1000);
  const status=()=>mode==='rec'?`Recording ${secs()}s. Tap stop when you finish the ayah.`:mode==='starting'?'Starting the microphone…':mode==='checking'?'Checking your tajweed… The first check can take up to a minute while the checker wakes up.':'Tap the microphone, recite the ayah, then tap stop. An AI teacher listens to your tajweed.';
  const issuesHTML=()=>{
    if(!result) return '';
    if(!result.same_ayah) return `<p class="score">This did not sound like ayah ${ex.a+1}. Make sure you recite the right ayah, then try again.</p>`;
    const list=(result.issues||[]).filter(i=>result.words[i.word]);
    if(!list.length) return `<p class="score">No mistakes heard. Mā shāʾ Allāh!</p>`;
    return `<p class="score">${list.length} thing${list.length>1?'s':''} to check</p><ul class="issues">${list.map(i=>`<li><span class="ar iw">${esc(result.words[i.word].text)}</span><span>${arInline(esc(i.message))}</span></li>`).join('')}</ul>`;
  };
  const draw=()=>{
    const ay=result?ws.map((w,i)=>`<span class="w ${result.words[i]&&result.words[i].ok?'good':'miss'}">${esc(w)}</span>`).join(' ')+anum:(revealed?ayahHTML(ex.id,ex.a):hiddenAyah);
    body.innerHTML=`<div class="q-kind">Recite aloud · ${meta(ex.id,ex.a)}</div><div class="q-title">${result?'Your tajweed check':'Recite the whole ayah from memory'}</div>
      ${!result&&st.showEn?`<p class="en">“${esc(v[2])}”</p>`:''}
      <div class="ayah ar" id="rc">${ay}</div>
      <div class="speak">
        ${mode==='done'?'':`<button class="mic ${mode==='rec'?'live':''}" id="mic" ${mode==='checking'||mode==='starting'?'disabled':''} aria-label="${mode==='rec'?'Stop recording':'Start recording'}">${mode==='rec'?ICON_STOP:ICON_MIC}</button><div class="sub" id="mic-status">${status()}</div>`}
        ${issuesHTML()}
        ${recURL?`<audio controls src="${recURL}" aria-label="Your recitation"></audio>`:''}
        <div class="tools">${hasAudio(ex.id)?`<button class="pill play ${rplay?'on':''}" id="rplay">${rplay?ICON_PAUSE+'Stop':ICON_PLAY+'Hear the reciter'}</button>`:''}</div>
      </div>
      <p class="note" style="text-align:center">${AI_NOTICE}</p>`;
    const mic=body.querySelector('#mic'); if(mic) mic.onclick=()=>mode==='rec'?stopRecording(false):startRec();
    const rp=body.querySelector('#rplay'); if(rp) rp.onclick=()=>{ if(rplay){stopAudio();return}
      if(mode==='rec'){toast('Finish recording first, then listen.');return}
      playRange(ex.id,ex.a,ex.a,{onState:on=>{rplay=on;const b=body.querySelector('#rplay');if(b&&L&&L.q[L.i]===ex){b.classList.toggle('on',on);b.innerHTML=on?ICON_PAUSE+'Stop':ICON_PLAY+'Hear the reciter'}}}); };
  };
  async function startRec(){
    stopAudio(); mode='starting'; draw();
    let stream;
    try{ stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true}}) }
    catch(e){ mode='idle'; draw(); toast('Microphone access is blocked. Allow it in your browser settings to record.'); return }
    if(!L||L.q[L.i]!==ex){ stream.getTracks().forEach(t=>t.stop()); return }
    const type=['audio/webm;codecs=opus','audio/webm','audio/mp4','audio/ogg;codecs=opus'].find(t=>MediaRecorder.isTypeSupported&&MediaRecorder.isTypeSupported(t));
    const rec=new MediaRecorder(stream,type?{mimeType:type}:undefined), chunks=[];
    rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
    rec.onstop=()=>stopped(new Blob(chunks,{type:rec.mimeType||type||'audio/webm'}));
    curRec={rec,stream,timer:setInterval(()=>{const el=body.querySelector('#mic-status');if(el&&mode==='rec')el.textContent=status();if(secs()>=85)stopRecording(false)},500)};
    t0=Date.now(); rec.start(); mode='rec'; draw();
  }
  async function stopped(blob){
    if(curRec) stopRecording(true);
    if(!L||L.q[L.i]!==ex) return;
    if(Date.now()-t0<800||blob.size<1500){ mode='idle'; draw(); toast('That recording was too short. Recite the whole ayah.'); return }
    if(recURL) URL.revokeObjectURL(recURL); recURL=URL.createObjectURL(blob);
    mode='checking'; draw();
    try{ result=await checkTajweed(blob,ex.id,ex.a+1) }
    catch(err){ if(!L||L.q[L.i]!==ex) return; mode='done'; revealed=true; draw(); toast(err.message); selfGrade(); return }
    if(!L||L.q[L.i]!==ex) return;
    mode='done'; draw();
    const okWords=result.words.filter(w=>w.ok).length;
    st.recits=st.recits||{}; st.recits[k]=Math.max(st.recits[k]||0, result.same_ayah?okWords/ws.length:0);
    const wordMistake=(result.issues||[]).some(i=>['missing','letter','extra'].includes(i.kind));
    const pass=result.same_ayah&&!wordMistake;
    grade(pass,null,!result.same_ayah?'That did not sound like the right ayah. It will come back before the lesson ends.'
      :!result.issues.length?'No mistakes heard.'
      :pass?'Your words were right. Look at the tajweed points above.'
      :'Some sounds were missed or changed. They are marked in red, and this ayah will come back.');
  }
  function selfGrade(){
    setFoot('',`<div class="row2"><button class="btn ghost" id="no">Not yet</button><button class="btn ok" id="yes">I had it</button></div>`);
    footIn.querySelector('#yes').onclick=()=>grade(true);
    footIn.querySelector('#no').onclick=()=>grade(false);
  }
  draw();
  setFoot('',`<button class="btn ghost wide" id="rev">Skip recording and check myself</button>`);
  footIn.querySelector('#rev').onclick=()=>{ stopRecording(true); mode='done'; revealed=true; draw(); selfGrade(); };
}
"""
s = rep(s, "/* ---------- session engine ---------- */", TAJWEED + "\n/* ---------- session engine ---------- */")
s = rep(s, "  else if(ex.t==='recall'){\n", "  else if(ex.t==='recall'){\n    if(canRecord()){ renderRecallTajweed(ex,v); return; }\n")
s = rep(s, "  body.parentElement.scrollTop=0; stopAudio();", "  body.parentElement.scrollTop=0; stopAudio(); stopRecording(true);")
s = rep(s, "function closeLesson(){stopAudio();", "function closeLesson(){stopRecording(true);stopAudio();")

# ---- 3b. Recitation playback with a standard <audio> element instead of Web Audio.
# iPhones mute Web Audio when the ringer switch is on silent, and Safari blocks sound that
# does not start from a tap. An <audio> element plays in silent mode and can be unlocked by a tap.
start = s.index("let actx=null, cur=null; const bufs={};")
end = s.index("const ICON_PLAY=")
s = s[:start] + r"""let cur=null; const players={};
function player(id){ if(!players[id]){ const a=new Audio(); a.preload='auto'; a.src='audio/'+id+'.mp3'; players[id]=a } return players[id] }
function unlockAudio(id){
  try{ if(navigator.audioSession) navigator.audioSession.type='playback' }catch(e){}
  if(!id||!hasAudio(id)) return;
  const a=player(id); if(a._unlocked) return;
  // play muted inside the tap so the browser lets this player start later on its own
  a._unlocked=true; a.muted=true;
  const p=a.play(); if(p&&p.then) p.then(()=>{ if(!cur||cur.a!==a){ a.pause(); a.muted=false } }).catch(()=>{ a._unlocked=false; a.muted=false });
}
function loadAudio(id){ const a=player(id); if(a.readyState<1) a.load(); return Promise.resolve(a) }
function stopAudio(){ if(cur){ const c=cur; cur=null; try{ c.a.pause() }catch(e){} c.done&&c.done() } }
function playSegment(me,a,t0,t1){
  return new Promise((res,rej)=>{
    let raf=0, done=false;
    const cleanup=()=>{ done=true; cancelAnimationFrame(raf); a.removeEventListener('timeupdate',tick); a.removeEventListener('ended',finish); a.removeEventListener('error',fail) };
    const finish=()=>{ if(done) return; cleanup(); res() };
    const fail=()=>{ if(done) return; cleanup(); rej(a.error||new Error('audio error')) };
    const tick=()=>{ if(cur!==me){ finish(); return } if(!a.muted&&a.currentTime>=t1-0.04){ a.pause(); finish() } };
    const loop=()=>{ tick(); if(!done) raf=requestAnimationFrame(loop) };
    me.done=()=>{ try{ a.pause() }catch(e){} finish() };
    a.addEventListener('timeupdate',tick); a.addEventListener('ended',finish); a.addEventListener('error',fail);
    const go=p=>{ if(p&&p.catch) p.catch(err=>{ if(!done){ cleanup(); rej(err) } }); raf=requestAnimationFrame(loop) };
    if(a.readyState>=1){ a.muted=false; try{ a.currentTime=t0 }catch(e){} go(a.play()) }
    else{ // not loaded yet: start (muted) right away so the tap still counts, then jump to the ayah
      a.muted=true; go(a.play());
      a.addEventListener('loadedmetadata',()=>{ if(done) return; a.addEventListener('seeked',()=>{ if(!done) a.muted=false },{once:true}); try{ a.currentTime=t0 }catch(e){ a.muted=false } },{once:true});
    }
  });
}
async function playRange(id,a0,a1,{times=1,onState}={}){
  stopAudio(); if(!hasAudio(id)) return;
  try{ if(navigator.audioSession) navigator.audioSession.type='playback' }catch(e){}
  const a=player(id), T=AUDIO_TIMES[id], me={a,done:null}; cur=me; onState&&onState(true);
  try{
    for(let r=0;r<times&&cur===me;r++){
      for(let k=a0;k<=a1&&cur===me;k++) await playSegment(me,a,T[k],T[k+1]);
      if(r<times-1&&cur===me) await new Promise(res=>{ me.done=res; setTimeout(res,700) });
    }
  }catch(e){
    if(cur===me) toast(e&&e.name==='NotAllowedError'?'Tap Listen to hear the recitation.':'Could not play the recitation. Check your connection and try again.');
  }finally{ if(cur===me){ cur=null; try{ a.pause() }catch(e){} } onState&&onState(false) }
}
""" + s[end:]
s = rep(s, "  unlockAudio(); if(hasAudio(id)) loadAudio(id).catch(()=>{});", "  unlockAudio(id);")

# ---- 4. Styles for the tajweed results
s = rep(s, ".toast{", """.issues{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;width:100%;max-width:520px;text-align:left}
.issues li{display:grid;grid-template-columns:auto 1fr;gap:12px;align-items:center;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:8px 12px}
.issues .ari{font-family:var(--f-quran);font-size:1.3em;line-height:1;padding:0 2px}
.issues .iw{font-size:22px;line-height:1.8;color:var(--bad)}
.toast{""")

# ---- 5. About / credits (the model's licence requires the AI notice; the app has no ads and is free)
s = rep(s, "Recitation: Mishary Rashid Alafasy (Al-Fatihah and Juz ʿAmma), from versebyversequran.com via QuranHub. Always confirm your recitation with a teacher.</p></div>`;",
        "Recitation: Mishary Rashid Alafasy (Al-Fatihah and Juz ʿAmma), from versebyversequran.com via QuranHub. Tajweed checking: the Quran Muaalem model by obadx (QML licence). ${AI_NOTICE} Hifz Path is free, has no ads, and keeps your progress on this device.</p></div>`;")

# ---- 6. Data, page shell, PWA
s = s.replace("__INDEX__", index_json.replace("<", "\\u003c")).replace("__AUDIO__", times_json)
head_end = s.index("</style>") + len("</style>")
head, body = s[:head_end], s[head_end:]
head = head.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', "")
RESET = """<style>
:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
body{margin:0;font-size:14px}
img{max-width:100%}
</style>
"""
page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="description" content="Memorize the Quran in short daily lessons, with recitation audio and AI tajweed feedback. Free, no ads.">
<meta name="theme-color" content="#2742A8">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icons/icon-192.png">
<link rel="apple-touch-icon" href="icons/icon-192.png">
<script src="config.js"></script>
{RESET}{head}
</head>
<body>
{body}
<script>if('serviceWorker' in navigator) addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{{}}));</script>
</body>
</html>
"""
assert "claude.use" not in page, "a Claude-only call is left in the page"
(DOCS / "index.html").write_text(page)
print("wrote", DOCS / "index.html", len(page) // 1024, "KB")
