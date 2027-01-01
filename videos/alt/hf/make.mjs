// ALT pipeline (HyperFrames + Kokoro af_heart). Not the main engine.
// node make.mjs voice        -> out/voice.json, out/mix.wav
// node make.mjs chunk I N    -> index.html for chunk I of N (also writes frames.txt)
import {execFileSync as x} from 'node:child_process';
import fs from 'node:fs';
const FPS=30, here=new URL('.',import.meta.url).pathname;
// project name comes from the branch: alt-render/<name>-<n>
const NAME=(process.env.GITHUB_REF_NAME||'').split('/')[1]?.replace(/-\d+$/,'')||'bike';
const BOARD=here+'../'+NAME+'.storyboard.json', PAGE=here+'../'+NAME+'.html';
const script=JSON.parse(fs.readFileSync(BOARD)).script;
const run=(c,a)=>x(c,a,{stdio:['ignore','pipe','inherit']}).toString();
const dur=f=>+run('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',f]);
const total=V=>V[V.length-1].end+0.3+1.9; // same as DURATION in bike.html
fs.mkdirSync('out',{recursive:true});
if(process.argv[2]==='voice'){
  // hard gate: a thin storyboard or page never reaches the render
  x('python3',['scripts/alt_storyboard_validate.py',BOARD,PAGE],{stdio:'inherit'});
  run('ffmpeg',['-v','error','-y','-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','0.3','out/lead.wav']);
  let t=0.3;const V=[],list=["file 'lead.wav'"];
  script.forEach((text,i)=>{
    const d=`out/seg${i}`;fs.mkdirSync(d,{recursive:true});
    run('hyperframes',['tts',text,'--voice','af_heart','--output',`${d}/raw.wav`]);
    run('ffmpeg',['-v','error','-y','-i',`${d}/raw.wav`,'-af','apad=pad_dur=0.3','-ar','48000','-ac','1',`${d}/a.wav`]);
    const len=dur(`${d}/a.wav`), spoken=len-0.3;
    run('hyperframes',['transcribe',`${d}/a.wav`,'--model','small.en','--dir',d]);
    const j=JSON.parse(fs.readFileSync(`${d}/transcript.json`));
    const h=(Array.isArray(j)?j:j.words).filter(w=>w.text&&w.text.trim());
    const own=text.split(' '), a=h.length?h[0].start:0, b=h.length?h[h.length-1].end:spoken;
    const starts=own.map((w,n)=>t+(h.length===own.length?h[n].start:a+(b-a)*n/own.length));
    const words=own.map((w,n)=>({text:w,start:+starts[n].toFixed(3),end:+(n+1<own.length?starts[n+1]:t+spoken).toFixed(3)}));
    V.push({start:+t.toFixed(3),end:+(t+spoken).toFixed(3),text,words});
    list.push(`file 'seg${i}/a.wav'`);t+=len;
  });
  const T=+total(V).toFixed(2);
  if(T>60)throw new Error('video is '+T+' s, limit 60');
  fs.writeFileSync('out/list.txt',list.join('\n'));
  run('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i','out/list.txt','-ar','48000','out/voice.wav']);
  const pad='0.035*(sin(2*PI*110*t)+0.6*sin(2*PI*165*t)+0.4*sin(2*PI*220*t))*(0.75+0.25*sin(2*PI*0.25*t))';
  run('ffmpeg',['-v','error','-y','-i','out/voice.wav','-f','lavfi','-i',`aevalsrc='${pad}':s=48000:d=${T}`,'-filter_complex',`[0]apad[v];[1]lowpass=f=900,afade=t=in:d=1,afade=t=out:st=${T-1.5}:d=1.5[m];[v][m]amix=inputs=2:duration=shortest:normalize=0,loudnorm=I=-14:TP=-1.5`,'-ar','48000','out/mix.wav']);
  fs.writeFileSync('out/voice.json',JSON.stringify(V));
  console.log('duration',T);
}else{
  const i=+process.argv[3], n=+process.argv[4];
  const V=JSON.parse(fs.readFileSync('out/voice.json'));
  const F=Math.round(total(V)*FPS), first=Math.floor(F*i/n), frames=Math.floor(F*(i+1)/n)-first;
  const D=(frames/FPS).toFixed(4), T0=(first/FPS).toFixed(4);
  const shim=`<script src="https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"></script>
<script>window.VOICE=${JSON.stringify(V)};
window.FX={rand:k=>{const v=Math.sin(k*127.1+311.7)*43758.5453;return v-Math.floor(v)},
captions:(el,t,i,o)=>{const W=VOICE[i].words;let w=0;W.forEach((x,k)=>{if(t>=x.start)w=k});const a=Math.floor(w/4)*4;el.innerHTML=t<VOICE[i].start?'':W.slice(a,a+4).map((x,k)=>'<span style="color:'+(a+k===w?o.color:'#fff')+'">'+x.text+'</span>').join(' ')}};</script>`;
  const drive=`<script>const T0=${T0},tl=gsap.timeline({paused:true});
tl.to({v:0},{v:1,duration:${D},ease:'none',onUpdate:()=>seek(T0+tl.time())});
window.__timelines={bike:tl};window.addEventListener('hf-seek',e=>seek(T0+e.detail.time));seek(T0);</script>`;
  let html=fs.readFileSync(PAGE,'utf8');
  const swap=(a,b)=>{if(!html.includes(a))throw new Error('missing in page: '+a);html=html.replace(a,()=>b)};
  swap('<script src="lib/toolbox.js"></script>',shim);
  swap('<svg id="s"',`<div id="root" data-composition-id="bike" data-start="0" data-width="1080" data-height="1920" data-duration="${D}" style="position:relative;width:1080px;height:1920px;overflow:hidden">\n<svg id="s"`);
  swap('<div id="cap"></div>','<div id="cap"></div>\n</div>');
  fs.writeFileSync('index.html',html+drive);
  fs.writeFileSync('frames.txt',String(frames));
  // stills for the one preview: middle of each line
  fs.writeFileSync('times.txt',V.map(v=>(v.start+(v.end-v.start)*0.8).toFixed(2)).join(','));
}
