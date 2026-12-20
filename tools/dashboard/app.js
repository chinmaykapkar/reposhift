"use strict";
const el = id => document.getElementById(id);
const sample = JSON.parse(el("sample").textContent);
const steps = [
 ["Inspect routes","2 routes","Will checkout survive the upgrade?",
  "Two notebooks cost $30. After a $5 discount and $4 shipping, the shopper owes $29. Follow that total as we move the API from Flask to FastAPI.",
  "GET /checkout/7     Order total\nGET /shipping       Delivery cost","Record replies","Original checkout"],
 ["Freeze replies","2 stable","Remember what worked.",
  "RepoShift asks Flask twice and checks the saved replies once more. Both routes agree. These answers become the tests for the upgrade.",
  'GET /checkout/7    200  {"total":29}\nGET /shipping      200  {"standard":4}',"Rewrite a copy","Baseline saved"],
 ["Migrate code","Copy only","Change the route, keep the math.",
  "RepoShift converts the path and adds a type for the cart number. The pricing calculation stays untouched. One line still means something different in FastAPI.",
  '- @app.get("/checkout/<int:cart_id>")\n+ @app.get("/checkout/{cart_id}")\n  return quote, 200',"Compare replies","Ready to test"],
 ["Detect failure","1 of 2 matched","The server says OK. The total is missing.",
  "Flask uses 200 as the HTTP status. FastAPI put that number inside a list with the quote. The checkout looks for reply.total and finds nothing. Shipping still works.",
  'Expected   {"total":29}\nReceived   [{"total":29}, 200]',"Show repair","Total unavailable"],
 ["Repair & retest","2 of 2 matched","The $29 total is back.",
  "The quote inside the list matches exactly. RepoShift moves the status to the route and returns the quote alone. It reruns both tests. A changed price would stop this repair.",
  '+ @app.get("/checkout/{cart_id}", status_code=200)\n- return quote, 200\n+ return quote',"Verify patch","Both routes match"],
 ["Verify patch","2 of 2 matched","The patch works on a fresh copy.",
  "Git applies the patch to a clean copy of the original. Both requests match again in a new container. Review the patch before merging. Only these two samples were checked.",
  'First rewrite    1/2 matched\nAfter repair     2/2 matched\nFresh patch      2/2 matched',"Start again","Patch verified"]
];
let index = 0, endpoint = 0, timer = null;
function button(parent, label, action) {
 const item = document.createElement("button");
 item.innerHTML = label;
 item.onclick = action;
 el(parent).append(item);
 return item;
}
const nav = steps.map((s,i)=>button("steps","<i></i>"+s[0],()=>go(i)));
el("matrix").innerHTML="<small><span>Endpoint</span><span>First</span><span>Fixed</span><span>Patch</span></small>";
const rows = sample.ids.map((id,i)=>button("matrix","<span>"+id+"</span><i></i><i></i><i></i>",()=>{
 pause(); endpoint=i; compare();
}));
function text(id,value){el(id).textContent=value;}
function compare(){
 rows.forEach((r,i)=>{
   r.setAttribute("aria-pressed",i===endpoint);
   r.querySelectorAll("i").forEach((cell,n)=>{
     const pending=index<3+n, failed=!i&&!n;
     cell.className=pending?"":failed?"fail":"ok";
     cell.textContent=pending?"\u2013":failed?"\u00d7":"\u2713";
     cell.setAttribute("aria-label",pending?"Pending":failed?"Different":"Matched");
   });
 });
 const value=endpoint?'{"standard":4}':'{"total":29}';
 const broken=index===3 && !endpoint;
 text("route",sample.ids[endpoint]);
 text("original",value);
 text("targetLabel",["FastAPI","FastAPI","FastAPI","First FastAPI reply","After repair","Patched copy"][index]);
 text("target",index<3?"Awaiting test":broken?'[{"total":29}, 200]':value);
 el("target").classList.toggle("fail",broken);
 text("note",index<3?"Preview of the sampled field. The comparison comes next.":broken?"Object became a list. The status code did not change.":"Field excerpt shown. The full response passed comparison.");
}
function render(){
 const [,badge,title,body,snippet,next,stamp]=steps[index];
 nav.forEach((item,i)=>{
   item.classList.toggle("done",i<index);
   if(i===index)item.setAttribute("aria-current","step");else item.removeAttribute("aria-current");
   item.firstChild.textContent=i<index?"\u2713":i+1;
 });
 if(matchMedia("(max-width:930px)").matches)el("steps").scrollLeft=nav[index].offsetLeft-20;
 document.querySelector(".stage").classList.toggle("broken",index===3);
 text("counter","Step 0"+(index+1)+" / 06");
 text("badge",badge);text("headline",title);text("copy",body);text("snippet",snippet);
 text("next",next+" \u2192");text("stamp",stamp);text("price",index===3?"Missing":"$29.00");
 el("prev").disabled=index===0;
 compare();
}
function pause(){
 clearInterval(timer);timer=null;
 text("play",index===5?"\u21bb Replay walkthrough":"\u25b6 Play walkthrough");
}
function go(i){index=i;pause();endpoint=0;render();}
el("prev").onclick=()=>go(index-1);
el("next").onclick=()=>go((index+1)%steps.length);
el("play").onclick=()=>{
 if(timer){pause();return;}
 if(index===5)go(0);
 text("play","\u2161 Pause walkthrough");
 timer=setInterval(()=>{
   index++;endpoint=0;render();
   if(index===5)pause();
 },7000);
};
function modal(patch){
 pause();
 text("modalTitle",patch?"Review migration.patch":"Reproduce the checkout run");
 text("content",patch?sample.patch:
 "After preparing both Docker images as described in README.md, run:\n\nuv run --locked reposhift migrate fixtures/flask_checkout --goal flask-to-fastapi --out runs/checkout\n\nuv run --locked pytest -q runs/checkout/tests\n\nOpen report.json from that folder to compare its history with this example. Only matching, completed checkout runs are supported. Files stay in this browser.");
 el("download").hidden=!patch;
 el("modal").showModal();
}
el("download").href=URL.createObjectURL(new Blob([sample.patch],{type:"text/plain"}));
el("diff").onclick=()=>modal(true);
el("help").onclick=()=>modal(false);
el("close").onclick=()=>el("modal").close();
el("open").onclick=()=>{pause();el("file").click();};
function sameValue(a,b){
 if(a===b)return true;
 if(!a || !b || typeof a!=="object" || typeof b!=="object" || Array.isArray(a)!==Array.isArray(b))return false;
 const keys=Object.keys(a);
 return keys.length===Object.keys(b).length && keys.every(k=>Object.hasOwn(b,k) && sameValue(a[k],b[k]));
}
function matches(r){
 const h=r.history, repair=r.repairs[0];
 const [a,b]=h[0].differences[0];
 return r.status==="passed" && r.cases===2 && r.skipped_routes===0 && r.source===sample.source &&
   r.target_sha256===sample.final && r.checks["Flask replay"]==="passed" &&
   r.checks.staged==="passed" && r.checks.patched==="passed" &&
   r.attempts===3 && h.length===3 && r.repairs.length===1 && repair.case===sample.ids[0] &&
   repair.before===sample.first && repair.after===sample.final &&
   h.every((run,i)=>run.stage===(i===2?"patched":"staged") && run.passed===(i?2:1) &&
     run.sha256===(i?sample.final:sample.first) && run.differences.length===(i?0:1)) &&
   a.id===sample.ids[0] && b.id===a.id && a.status===200 && b.status===200 &&
   a.body.total===29 && Array.isArray(b.body) && b.body.length===2 && b.body[1]===200 &&
   sameValue(a.body,b.body[0]);
}
el("file").onchange=async event=>{
 const file=event.target.files[0]; if(!file)return;
 event.target.value="";
 el("notice").hidden=false;
 try{
   if(file.size>1024*1024)throw Error();
   const report=JSON.parse(await file.text());
   if(!matches(report))throw Error();
   text("mode","Local checkout report");
   text("notice","Report matches this example. "+report.attempts+" runs \u00b7 "+report.repairs.length+" repair \u00b7 "+report.history[2].passed+" routes matched. Replay to see the steps.");
   go(5);
 }catch{
   text("mode","Guided example");
   text("notice","Could not match this file. Choose a completed checkout report.json under 1 MB. Showing the guided example.");
   go(0);
 }
};
render();
