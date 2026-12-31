import {execFileSync as x} from 'node:child_process';
import fs from 'node:fs';
const L=[
"Eight planets circle our Sun. Let's meet them one by one.",
"Mercury is the smallest. Its year lasts only eighty eight days.",
"Venus is the hottest, at about four hundred sixty five degrees Celsius.",
"Earth is the only world known to have life.",
"Mars has Olympus Mons, the tallest volcano we know.",
"Jupiter is so big that over one thousand Earths could fit inside.",
"Saturn's famous rings are made mostly of ice.",
"Uranus is tipped over, spinning almost on its side.",
"Neptune has winds faster than two thousand kilometers per hour.",
"Eight planets, one solar system. Which one would you visit?"];
const run=(c,a)=>x(c,a,{stdio:['ignore','pipe','inherit']}).toString();
const dur=f=>+run('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',f]);
let t=0;const S=[],list=[];
L.forEach((text,i)=>{
 const d=`seg${i}`;fs.mkdirSync(d,{recursive:true});
 run('hyperframes',['tts',text,'--voice','af_heart','--output',`${d}/raw.wav`]);
 run('ffmpeg',['-v','error','-y','-i',`${d}/raw.wav`,'-af','apad=pad_dur=0.45','-ar','48000','-ac','1',`${d}/a.wav`]);
 const len=dur(`${d}/a.wav`);
 run('hyperframes',['transcribe',`${d}/a.wav`,'--model','small.en','--dir',d]);
 const j=JSON.parse(fs.readFileSync(`${d}/transcript.json`));
 const h=(Array.isArray(j)?j:j.words).filter(w=>w.text&&w.text.trim());
 if(!h.length)throw new Error('no words from whisper, seg '+i);
 const own=text.split(' '),a=h[0].start,b=h[h.length-1].end;
 const words=own.map((w,n)=>({text:w,start:+(t+(h.length===own.length?h[n].start:a+(b-a)*n/own.length)).toFixed(3)}));
 console.log('seg',i,'len',len,'whisper',h.map(w=>w.text).join(' '));
 S.push({start:+t.toFixed(3),len,words});list.push(`file '${d}/a.wav'`);t+=len;});
fs.writeFileSync('list.txt',list.join('\n'));
run('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i','list.txt','-af','loudnorm=I=-15:TP=-1.5','-ar','48000','voice.wav']);
const T=(t+0.8).toFixed(2);
fs.writeFileSync('index.html',fs.readFileSync('scene.html','utf8').replaceAll('__DUR__',T).replace('__SCENES__',JSON.stringify(S)));
console.log('duration',T);
