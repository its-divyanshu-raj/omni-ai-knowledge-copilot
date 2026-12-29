"use strict";
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const node=document.createElement(tag);node.textContent=text??"";if(cls)node.className=cls;return node};
async function api(path,body){const res=await fetch(path,body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});const data=await res.json();if(!res.ok)throw new Error(data.error||"Request failed");return data}
let cloudEnabled=false;
function state(s){cloudEnabled=s.mode.startsWith("OpenAI cloud: ");$("retrieval").textContent=s.retrieval;$("embedding").textContent=s.embedding?JSON.stringify(s.embedding,null,2):"Lexical vectors. Start with --semantic to use neural embeddings.";$("docs").replaceChildren();s.documents.forEach(d=>{const n=el("div",d.name,"doc");n.append(el("small",d.characters+" characters"));$("docs").append(n)});$("count").textContent=s.documents.length;$("chunks").textContent=s.chunks;$("mode").textContent=s.mode}
function bubble(role,text,cls){const b=el("div",null,"bubble "+cls);b.append(el("strong",role),el("div",text));$("messages").append(b);$("messages").scrollTop=$("messages").scrollHeight;return b}
function inspect(data,mode){$("json").textContent=JSON.stringify(mode==="ask"?data.result:data,null,2);$("trace").replaceChildren();$("sources").replaceChildren();if(mode==="ask"){data.trace.forEach(t=>$("trace").append(el("li",t.stage+" · "+t.detail)));for(const s of data.sources){const n=el("div",null,"source");n.append(el("b","["+s.id+"] "+s.name+(s.page?" · page "+s.page:"")+" · part "+s.part),el("div","Similarity: "+s.score+(s.selected?" · in context":" · not included")),el("p",s.text));$("sources").append(n)}if(!data.sources.length)$("sources").textContent="No matching evidence.";const b=data.budget;const m=el("div",null,"meter");const fill=el("span");fill.style.width=Math.min(100,100*b.input/b.window)+"%";m.append(fill);$("budget").replaceChildren(m,el("p",b.input+" / "+b.window+" estimated units · "+b.reserved+" reserved for answer","small muted"))}else{data.trace.forEach(t=>$("trace").append(el("li",t.tool+" → "+(t.result.error?"Rejected":JSON.stringify(t.result).slice(0,130)))));$("budget").textContent="Agent tool calls: "+data.trace.length+" / 4";$("sources").textContent="See actual tool results in structured output."}}
let busy=false;
async function run(question,mode){if(busy||!question.trim())return;if(mode==="ask"&&cloudEnabled&&!confirm("Send this question and selected document passages to OpenAI? API usage may cost money."))return;busy=true;$("send").disabled=true;document.querySelector(".welcome")?.remove();bubble("YOU",question,"user");const pending=bubble("OMNI AI","Working…","answer");try{const data=await api("/api/"+mode,{question,confirm_cloud:mode==="ask"&&cloudEnabled});pending.lastChild.textContent=mode==="ask"?data.result.answer+"\n\nSources: "+(data.result.source_ids.map(id=>{const s=data.sources.find(x=>x.id===id);return "["+id+"] "+(s?s.name+(s.page?" p. "+s.page:""):"")}).join(", ")||"none"):data.answer;inspect(data,mode)}catch(e){pending.lastChild.textContent=e.message;pending.classList.add("error")}finally{busy=false;$("send").disabled=false;$("messages").scrollTop=$("messages").scrollHeight}}
$("preview").addEventListener("click",async()=>{
 const question=$("question").value.trim();if(!question){$("question").focus();return}
 $("preview").disabled=true;try{const r=await api("/api/preview",{question});$("payload").textContent=JSON.stringify(r,null,2);$("payload").scrollIntoView({block:"nearest"});}catch(e){$("payload").textContent=e.message}finally{$("preview").disabled=false}
});
$("query").addEventListener("submit",e=>{e.preventDefault();run($("question").value,document.querySelector('input[name=mode]:checked').value)});
document.querySelectorAll("[data-question]").forEach(b=>b.addEventListener("click",()=>{$("question").value=b.dataset.question;document.querySelector('input[value='+b.dataset.mode+']').checked=true;run(b.dataset.question,b.dataset.mode)}));
$("file").addEventListener("change",async()=>{const f=$("file").files[0];if(!f)return;$("uploadstatus").textContent="Indexing…";try{if(/\.pdf$/i.test(f.name)){
if(f.size>2000000)throw new Error("PDF exceeds 2 MB.");
const bytes=new Uint8Array(await f.arrayBuffer());let binary="";for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
state(await api("/api/pdf",{name:f.name,base64:btoa(binary)}));
}else{if(f.size>96000)throw new Error("Document is too large.");if(!/\.(txt|md|csv|json)$/i.test(f.name))throw new Error("Use PDF or plain text.");state(await api("/api/upload",{name:f.name,text:await f.text()}));}$("uploadstatus").textContent="Indexed "+f.name}catch(e){$("uploadstatus").textContent=e.message}finally{$("file").value=""}});
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>{document.querySelectorAll(".nav").forEach(n=>n.classList.toggle("active",n===b));$("copilot").hidden=b.dataset.view!=="copilot";$("evals").hidden=b.dataset.view!=="evals"}));
$("runEvals").addEventListener("click",async()=>{$("runEvals").disabled=true;$("score").textContent="Running…";try{const r=await api("/api/evals");$("score").textContent=r.passed+" / "+r.total+" passed · "+r.pass_rate+"% offline regression score";$("evalresults").replaceChildren();r.cases.forEach(c=>{const n=el("div",null,"case");n.append(el("span",c.case),el("span",c.passed?"PASS":"FAIL",c.passed?"pass":"error"));$("evalresults").append(n)})}catch(e){$("score").textContent=e.message}finally{$("runEvals").disabled=false}});
$("theme").addEventListener("click",()=>{document.body.classList.toggle("light");localStorage.setItem("omni-theme",document.body.classList.contains("light")?"light":"dark")});if(localStorage.getItem("omni-theme")==="light")document.body.classList.add("light");
api("/api/state").then(state).catch(e=>$("uploadstatus").textContent=e.message);

let lastLive=[];
$("runLiveEvals").addEventListener("click",async()=>{
const button=$("runLiveEvals");button.disabled=true;$("runEvals").disabled=true;$("saveEvalReport").disabled=true;lastLive=[];$("liveResults").replaceChildren();
try{
 const config=await api("/api/live-cases");if(!config.enabled)throw Error("Run Start Local AI.command to enable local semantic mode.");
 for(const [i,c] of config.cases.entries()){
 $("liveScore").textContent="Running "+(i+1)+" of "+config.cases.length+": "+c.label;
 let r;try{r=await api("/api/live-eval",{case_id:c.id})}catch(e){r={id:c.id,label:c.label,passed:false,error:e.message}}
 lastLive.push(r);const n=el("div",null,"case");n.append(el("span",r.label+" · "+(r.elapsed_ms!=null?(r.elapsed_ms/1000).toFixed(1)+" s":""),""),el("span",r.passed?"PASS":r.error?"ERROR":"FAIL",r.passed?"pass":"error"));$("liveResults").append(n);
 const details=el("details");details.append(el("summary","Inspect result"),el("pre",JSON.stringify(r,null,2)));$("liveResults").append(details);
 }
 const passed=lastLive.filter(r=>r.passed).length;$("liveScore").textContent=passed+" / "+lastLive.length+" live model cases passed";$("saveEvalReport").disabled=false;
}catch(e){$("liveScore").textContent=e.message}finally{button.disabled=false;$("runEvals").disabled=false}
});
$("saveEvalReport").addEventListener("click",()=>{
 const report={build:"10",timestamp:new Date().toISOString(),suite:"local-model-fixed-regression",passed:lastLive.filter(r=>r.passed).length,total:lastLive.length,cases:lastLive};
 const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:"application/json"}));const a=el("a");a.href=url;a.download="omni-build-10-evaluation.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
