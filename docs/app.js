"use strict";
const samples=[
{name:"Fictional handbook · Expenses",text:"Reimbursement forms must be submitted within 14 calendar days."},
{name:"Fictional handbook · Working remotely",text:"Staff may work from home on Fridays with manager approval."},
{name:"Fictional handbook · Account access",text:"Reset a forgotten password in the account portal."},
{name:"Fictional handbook · Cafeteria",text:"Cafeteria lunch begins at noon."},
{name:"Fictional travel note",text:"The hotel limit is INR 3500 per night."}];
const stop=new Set("a an the is are was were be been do does did i me my our your can could what how when where which who to for of in on at by from with and or must should may".split(" "));
function tokens(text){return (text.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]).filter(x=>!stop.has(x))}
function rank(query,docs){
 const all=docs.map(d=>tokens(d.text+" "+d.name));const vocab=new Set(all.flat());const idf=new Map([...vocab].map(w=>[w,Math.log((docs.length+1)/(1+all.filter(t=>t.includes(w)).length))+1]));
 function vector(t){const map=new Map();for(const w of t)if(idf.has(w))map.set(w,(map.get(w)||0)+idf.get(w));return map}
 const q=vector(tokens(query)); const norm=(v)=>Math.sqrt([...v.values()].reduce((sum,x)=>sum+x*x,0)); const qn=norm(q);
 return all.map((t,i)=>{const v=vector(t);let dot=0;for(const [k,x] of q)dot+=x*(v.get(k)||0);return {...docs[i],id:i+1,score:qn*norm(v)?dot/(qn*norm(v)):0}}).filter(d=>d.score>=0.12).sort((a,b)=>b.score-a.score).slice(0,3);
}
if(typeof module!=="undefined")module.exports={rank,tokens,samples};
if(typeof document!=="undefined"){
let docs=samples.map(x=>({...x}));const $=id=>document.getElementById(id);const node=(tag,txt,cls)=>{const e=document.createElement(tag);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e};
function renderDocs(){$("docCount").textContent=docs.length;$("docList").replaceChildren(...docs.map((d,i)=>{const x=node("div",null,"doc");x.append(node("strong",d.name),node("span",`${d.text.length} characters · source ${i+1}`));return x}))}
function run(){
 const q=$("question").value.trim();if(!q)return;const hits=rank(q,docs);
 $("tokens").textContent=tokens(q).join(" · ")||"No searchable terms";
 $("answer").replaceChildren(node("p",hits.length?"Retrieved evidence (quoted, not generated)":"Insufficient matching evidence.","eyebrow"));
 $("scores").replaceChildren();
 for(const h of hits){let block=node("div",null,"hit");block.append(node("strong",`[${h.id}] ${h.name}`),node("p",h.text));$("answer").append(block);let score=node("p",`Source ${h.id} · ${h.score.toFixed(3)}`);let meter=node("div",null,"meter");let bar=node("span");bar.style.width=(Math.round(h.score*100))+"%";meter.append(bar);$("scores").append(score,meter);}
 if(!hits.length)$("scores").textContent="No passage cleared the similarity threshold.";
}
$("queryForm").addEventListener("submit",ev=>{ev.preventDefault();run()});document.querySelectorAll("[data-query]").forEach(b=>b.addEventListener("click",()=>{$("question").value=b.dataset.query;run()}));
$("file").addEventListener("change",async ev=>{const f=ev.target.files[0];if(!f)return;try{if(!/\.(txt|md)$/i.test(f.name)||f.size>24000)throw Error("Choose a text file under 24 KB.");let text=(await f.text()).trim();if(!text)throw Error("The document is empty.");if(docs.length>=40)throw Error("Reset sample data before adding more documents.");for(let i=0;i<text.length;i+=700){if(docs.length>=40)break;docs.push({name:f.name+" · chunk "+(Math.floor(i/700)+1),text:text.slice(i,i+700)})}renderDocs();$("uploadStatus").textContent="Indexed locally in this browser session."}catch(e){$("uploadStatus").textContent=e.message}finally{ev.target.value=""}});
$("reset").addEventListener("click",()=>{docs=samples.map(x=>({...x}));renderDocs();$("uploadStatus").textContent="Sample documents restored.";run()});
renderDocs();run();
const palettes=[
["Ocean Teal","#72e9d4","#6b8dff","#172a49","#08796d"],
["Royal Gold","#ffd78a","#a78bfa","#372453","#8a5b17"],
["Electric Blue","#81c6ff","#7c58ff","#192e6a","#135ca8"],
["Crimson","#ff7b9a","#ffad65","#4b1c35","#b02b4d"],
["Emerald","#89f5a4","#28b6c5","#143932","#16733a"],
["Rose Quartz","#ffa9da","#bb8aff","#492743","#a13683"],
["Arctic Ice","#c1f0ff","#75a6ff","#263e55","#35679f"],
["Sunset","#ffbd78","#ff6e8c","#4a2d36","#9e4c13"],
["Cyber Lime","#d5fb7c","#7bd6ff","#303c1e","#557400"],
["Midnight Violet","#d0b9ff","#7688f9","#302447","#6551a4"]];
let paletteIndex=0,cycle=null;
const root=document.documentElement;
function setPalette(i){paletteIndex=i;const [name,a,b,halo,strong]=palettes[i];root.style.setProperty("--accent",a);root.style.setProperty("--blue",b);root.style.setProperty("--halo",halo);root.style.setProperty("--strong",strong);$("paletteName").textContent=name;document.querySelectorAll(".swatch").forEach((el,j)=>el.setAttribute("aria-pressed",String(i===j)));try{localStorage.setItem("omni-colour-v2",String(i))}catch(e){}}
palettes.forEach(([name,a,b],i)=>{const btn=node("button",null,"swatch");btn.type="button";btn.title=name;btn.setAttribute("aria-label",name);btn.setAttribute("aria-pressed","false");btn.style.setProperty("--sw1",a);btn.style.setProperty("--sw2",b);btn.append(node("i"),node("span",name));btn.addEventListener("click",()=>{stopCycle();setPalette(i)});$("palettes").append(btn)});
function stopCycle(){if(cycle){clearInterval(cycle);cycle=null;}$("autoPalette").textContent="▶ Play transitions";$("autoPalette").setAttribute("aria-pressed","false")}
$("autoPalette").addEventListener("click",()=>{if(cycle){stopCycle();return}setPalette((paletteIndex+1)%palettes.length);cycle=setInterval(()=>setPalette((paletteIndex+1)%palettes.length),1600);$("autoPalette").textContent="Ⅱ Pause transitions";$("autoPalette").setAttribute("aria-pressed","true")});
function setLight(light){root.classList.toggle("light",light);$("lightMode").textContent=light?"☾ Dark mode":"☀ Light mode";$("lightMode").setAttribute("aria-pressed",String(light));try{localStorage.setItem("omni-light",String(light))}catch(e){}}
$("lightMode").addEventListener("click",()=>setLight(!root.classList.contains("light")));
let saved=9,light=false;try{saved=Number(localStorage.getItem("omni-colour-v2")||9);light=localStorage.getItem("omni-light")==="true"}catch(e){}setPalette(Number.isInteger(saved)&&saved>=0&&saved<10?saved:9);setLight(light);
fetch("evaluation.json").then(r=>{if(!r.ok)throw Error("Unavailable");return r.json()}).then(data=>{$("evalResults").replaceChildren(...data.cases.map(c=>{const a=node("article");const detail=node("div");detail.append(node("strong",c.label),node("p",c.question),node("p",c.answer?.answer||c.error||""));a.append(detail,node("span",`${c.passed?"PASS":"FAIL"} · ${(c.elapsed_ms/1000).toFixed(2)}s`,"pass"));return a}))}).catch(()=>{$("evalResults").textContent="The recorded report is unavailable in this preview. Download the JSON to inspect it."});
}
