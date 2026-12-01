"""Interactive "Main 3D + 2D" case player for the RMTI Streamlit site (version 2).

One self-contained component per case:
  * the Google Flow video (always silent) on the left;
  * the narration as a separate audio track with its own Voice on/off switch;
  * five chapter buttons (L, E, V, rho, trajectory) that jump the video and the voice together;
  * a 2D panel that highlights the factor being explained and shows the caption;
  * a live resilience slider: R = IR x (1 - rho), with the tier badge and the percent change.

IR (inherent risk) is either given directly or computed as L x E x V.
"""
from __future__ import annotations

import json
from typing import Optional, Sequence

import streamlit.components.v1 as components

_TEMPLATE = """
<style>
*{box-sizing:border-box}
body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:#0B1220;color:#fff}
.wrap{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);border-radius:8px;overflow:hidden;background:#0B1220}
@media(max-width:820px){.wrap{grid-template-columns:1fr}}
.stage{position:relative;background:#101a2e center/cover no-repeat;aspect-ratio:16/10}
.stage video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.chip{position:absolute;left:12px;top:12px;background:#fff;color:#0B1220;font-size:12px;font-weight:700;padding:3px 9px;border-radius:2px;z-index:2}
.cap{position:absolute;left:0;right:0;bottom:46px;padding:30px 18px 10px;font-size:15px;font-weight:600;line-height:1.35;
  background:linear-gradient(0deg,rgba(11,18,32,.92),rgba(11,18,32,0));z-index:2;min-height:84px}
.bar{position:absolute;left:0;right:0;bottom:0;display:flex;gap:6px;padding:8px 10px;background:rgba(11,18,32,.92);z-index:3;align-items:center}
button{font:inherit;cursor:pointer;border:0;border-radius:3px;padding:7px 11px;font-weight:700;font-size:12.5px;background:rgba(255,255,255,.14);color:#fff}
button:hover{background:rgba(255,255,255,.26)}
button.on{background:#fff;color:#0B1220}
button:focus-visible,input:focus-visible{outline:3px solid #3AA0E8;outline-offset:2px}
.sp{flex:1}
.panel{padding:18px 20px;display:flex;flex-direction:column;gap:11px}
.kick{font-size:12px;opacity:.78}.ttl{font-size:19px;font-weight:800;line-height:1.2}
.f{display:grid;grid-template-columns:44px 1fr auto;gap:8px;align-items:center;padding:7px 10px;border-left:4px solid #3A4A66;background:rgba(255,255,255,.05);
  font-size:13px;transition:background .25s,border-color .25s}
.f b{font-size:13px}.f small{display:block;opacity:.72;font-size:11.5px;line-height:1.3}
.f.on{background:rgba(58,160,232,.24);border-left-color:#3AA0E8}
.f .v{font-weight:800;font-variant-numeric:tabular-nums}
.sl label{display:flex;justify-content:space-between;font-size:13px;font-weight:600;margin-bottom:5px}
input[type=range]{width:100%;accent-color:#3AA0E8}
.bars{display:flex;gap:16px;align-items:flex-end;height:104px;border-bottom:1px solid rgba(255,255,255,.35)}
.col{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%}
.col i{display:block;width:62%;border-radius:2px 2px 0 0;transition:height .25s}
.col span{font-size:12px;font-weight:700;margin-bottom:4px}
.lab{display:flex;gap:16px;font-size:11.5px;opacity:.85}.lab div{flex:1;text-align:center}
.row{display:flex;justify-content:space-between;align-items:center;gap:10px}
.tier{display:inline-block;background:#fff;color:#0B1220;font-weight:800;font-size:13px;padding:4px 10px;border-radius:2px}
.delta{font-size:13px;font-weight:700}.note{font-size:11px;opacity:.7;line-height:1.4}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
<div class="wrap">
 <div class="stage" id="stage">
  <div class="chip">Main 3D + 2D</div>
  <div class="cap" id="cap" aria-live="polite"></div>
  <div class="bar" id="bar">
   <button id="play" aria-label="Play or pause">Play</button>
   <button id="voice" aria-pressed="false" aria-label="Narration on or off">Voice off</button>
   <span class="sp"></span><span id="chs"></span>
  </div>
 </div>
 <div class="panel">
  <div><div class="kick" id="kick"></div><div class="ttl" id="ttl"></div></div>
  <div id="factors"></div>
  <div class="sl"><label for="rho"><span>Resilience &rho; (your scenario)</span><span id="rv"></span></label>
   <input id="rho" type="range" min="0" max="0.95" step="0.01"></div>
  <div class="bars"><div class="col"><span id="b0v"></span><i id="b0" style="background:#D62839"></i></div>
   <div class="col"><span id="b1v"></span><i id="b1" style="background:#3AA0E8"></i></div></div>
  <div class="lab"><div>R now</div><div>R in your scenario</div></div>
  <div class="row"><span class="tier" id="tier"></span><span class="delta" id="delta"></span><button id="reset">Reset</button></div>
  <div class="note" id="note"></div>
 </div>
</div>
<script>
const D=__DATA__;
const $=id=>document.getElementById(id);
const IR=D.IR, R=(rho)=>IR*(1-rho);
const tier=r=>{for(let i=0;i<D.bands.length;i++){if(r>=D.bands[i][0]&&r<D.bands[i][1])return D.labels[i]}return D.labels[D.labels.length-1]};
const fmt=x=>x.toFixed(3);
$('kick').textContent=D.kicker;$('ttl').textContent=D.title;$('note').textContent=D.note||'';
$('factors').innerHTML=D.factors.map(f=>`<div class="f" data-k="${f[0]}"><b>${f[0]==='rho'?'1&minus;&rho;':f[0]}</b><span>${f[1]}<small>${f[2]}</small></span><span class="v" data-v="${f[0]}"></span></div>`).join('');
const stage=$('stage');if(D.poster)stage.style.backgroundImage=`url('${D.poster}')`;
let starts=D.chapters.map((c,i)=>i*8);
const chBtns=D.chapters.map((c,i)=>{const b=document.createElement('button');b.textContent=c[0]==='rho'?'\\u03c1':c[0];b.title=c[1];b.setAttribute('aria-label','Chapter '+(i+1));
  b.onclick=()=>seek(i);$('chs').appendChild(b);return b});
let vid=null,aud=null,voiceOn=false;
if(D.video){vid=document.createElement('video');vid.src=D.video;vid.muted=true;vid.loop=true;vid.playsInline=true;if(D.poster)vid.poster=D.poster;
  vid.setAttribute('aria-label',D.title);stage.insertBefore(vid,stage.firstChild);}
else{$('play').style.display='none';$('voice').style.display='none'}
if(D.audio){aud=new Audio(D.audio);aud.loop=true;aud.preload='auto'}else{$('voice').style.display='none'}
if(D.cues_url){fetch(D.cues_url).then(r=>r.json()).then(j=>{if(j.clip_start_seconds&&j.clip_start_seconds.length===D.chapters.length)starts=j.clip_start_seconds}).catch(()=>{})}
function current(t){let k=0;for(let i=0;i<starts.length;i++){if(t>=starts[i])k=i}return k}
function show(k){const c=D.chapters[k];document.querySelectorAll('.f').forEach(e=>e.classList.toggle('on',e.dataset.k===c[0]));
  $('cap').textContent=c[1];chBtns.forEach((b,i)=>b.classList.toggle('on',i===k))}
function seek(i){if(vid){vid.currentTime=starts[i]+0.01;if(aud&&voiceOn)aud.currentTime=vid.currentTime;if(vid.paused)play()}show(i)}
function play(){if(!vid)return;vid.play().then(()=>{$('play').textContent='Pause'}).catch(()=>{});if(aud&&voiceOn){aud.currentTime=vid.currentTime;aud.play().catch(()=>{})}}
function pause(){if(!vid)return;vid.pause();if(aud)aud.pause();$('play').textContent='Play'}
$('play').onclick=()=>{vid.paused?play():pause()};
$('voice').onclick=()=>{voiceOn=!voiceOn;$('voice').textContent=voiceOn?'Voice on':'Voice off';$('voice').classList.toggle('on',voiceOn);$('voice').setAttribute('aria-pressed',voiceOn);
  if(!aud)return;if(voiceOn){aud.currentTime=vid?vid.currentTime:0;if(!vid||!vid.paused)aud.play().catch(()=>{})}else aud.pause()};
if(vid){vid.addEventListener('timeupdate',()=>{show(current(vid.currentTime));
  if(aud&&voiceOn&&Math.abs(aud.currentTime-vid.currentTime)>0.4)aud.currentTime=vid.currentTime});
  const reduce=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!reduce)vid.play().then(()=>{$('play').textContent='Pause'}).catch(()=>{})}
else{let i=0;show(0);setInterval(()=>{i=(i+1)%D.chapters.length;show(i)},3500)}
const rho=$('rho');rho.value=D.rho_after;
function draw(){const r0=R(D.rho_now),r1=R(parseFloat(rho.value)),top=Math.max(r0,r1,1e-6);
  $('b0').style.height=(r0/top*100)+'%';$('b1').style.height=(r1/top*100)+'%';$('b0v').textContent=fmt(r0);$('b1v').textContent=fmt(r1);
  $('rv').textContent=parseFloat(rho.value).toFixed(2)+' (now '+D.rho_now.toFixed(2)+')';$('tier').textContent=tier(r1);
  const d=r0>0?((r1-r0)/r0*100):0;$('delta').textContent=(d<=0?'\\u2193 ':'\\u2191 ')+Math.abs(d).toFixed(1)+'% vs now';
  document.querySelectorAll('[data-v]').forEach(e=>{const k=e.dataset.v;e.textContent=k==='rho'?(1-parseFloat(rho.value)).toFixed(2):(D.vals&&D.vals[k]!=null?D.vals[k].toFixed(2):'')})}
rho.addEventListener('input',draw);$('reset').onclick=()=>{rho.value=D.rho_after;draw()};
show(0);draw();
</script>
"""


def case_player(
    title: str,
    kicker: str,
    rho_now: float,
    rho_after: float,
    tier_bands: Sequence[Sequence[float]],
    tier_labels: Sequence[str],
    chapters: Sequence[Sequence[str]],
    factors: Sequence[Sequence[str]],
    IR: Optional[float] = None,
    L: Optional[float] = None,
    E: Optional[float] = None,
    V: Optional[float] = None,
    video: Optional[str] = None,
    audio: Optional[str] = None,
    cues_url: Optional[str] = None,
    poster: Optional[str] = None,
    note: str = "",
    height: int = 700,
) -> None:
    """chapters = [("L", "caption"), ("E", "caption"), ("V", ...), ("rho", ...), ("R", ...)]; factors = [("L","Likelihood","text"), ...]."""
    if IR is None:
        if None in (L, E, V):
            raise ValueError("give IR, or L, E and V")
        IR = L * E * V
    vals = {k: v for k, v in (("L", L), ("E", E), ("V", V)) if v is not None}
    data = {"title": title, "kicker": kicker, "IR": IR, "rho_now": rho_now, "rho_after": rho_after,
            "bands": [list(b) for b in tier_bands], "labels": list(tier_labels),
            "chapters": [list(c) for c in chapters], "factors": [list(f) for f in factors], "vals": vals,
            "video": video, "audio": audio, "cues_url": cues_url, "poster": poster, "note": note}
    payload = json.dumps(data).replace("</", "<\\/")
    components.html(_TEMPLATE.replace("__DATA__", payload), height=height, scrolling=False)
