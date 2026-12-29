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
fetch("evaluation.json").then(r=>{if(!r.ok)throw Error("Unavailable");return r.json()}).then(data=>{$("evalResults").replaceChildren(...data.cases.map(c=>{const a=node("article");const detail=node("div");detail.append(node("strong",c.label),node("p",c.question),node("p",c.answer?.answer||c.error||""));a.append(detail,node("span",`${c.passed?"PASS":"FAIL"} · ${(c.elapsed_ms/1000).toFixed(2)}s`,"pass"));return a}))}).catch(()=>{$("evalResults").textContent="The recorded report is unavailable in this preview. Download the JSON to inspect it."});
}
