(()=>{ "use strict";
const $=s=>document.querySelector(s);
const board=$("#board"), toastEl=$("#toast");
const API="http://127.0.0.1:8001/api/v1/";
let MODE="demo", TOKEN=localStorage.getItem("tamir_board_token")||"";
let FLOW=[], COLS=[], CARDS=[], VEHICLES={};
function toast(m){ toastEl.textContent=m; toastEl.hidden=false; clearTimeout(toast._t); toast._t=setTimeout(()=>toastEl.hidden=true,3200); }
function headers(){ const h={"Content-Type":"application/json"}; if(TOKEN) h.Authorization="Token "+TOKEN; return h; }
async function api(path,opts){
  const r=await fetch(API+path,{headers:headers(),...(opts||{})});
  if(r.status===401){ setMode("demo"); toast("توکن نامعتبر است؛ حالت نمایشی"); throw 0; }
  const d=await r.json().catch(()=>({}));
  if(!r.ok) throw d;
  return d;
}
function setMode(m){
  MODE=m;
  const pill=$("#modePill");
  pill.textContent=m==="live"?"● زنده (API)":"○ نمایشی";
  pill.className="mode-pill "+m;
  $("#loginBar").hidden=m==="live";
  $("#logoutBtn").hidden=m!=="live";
  $("#demoNote").hidden=m!=="demo";
  $("#liveNote").hidden=m!=="live";
}
// ---------- DEMO ----------
const BOARD_FALLBACK={flow:["reception","diagnosis","waiting_approval","waiting_part","repair","testing","ready"],
columns:[{id:"reception",title:"پذیرش"},{id:"diagnosis",title:"تشخیص"},{id:"waiting_approval",title:"منتظر تایید"},{id:"waiting_part",title:"منتظر قطعه"},{id:"repair",title:"تعمیر"},{id:"testing",title:"تست"},{id:"ready",title:"آماده تحویل"}],
cards:[
{id:"REC-1405-00124",vehicle:"پژو 206 • ۱۲الف۳۴۵",km:145200,problem:"صدای تق‌تق صبح‌ها",status:"reception",priority:"pr-normal"},
{id:"REC-1405-00123",vehicle:"سمند • ۷۸ب۹۱۰",km:98000,problem:"کمک‌فنر عقب",status:"diagnosis",priority:"pr-high"},
{id:"RO-00101",vehicle:"پژو 206 • ۱۲الف۳۴۵",km:145200,problem:"تعویض لنت جلو",status:"waiting_approval",priority:"pr-high"},
{id:"RO-00102",vehicle:"سمند • ۷۸ب۹۱۰",km:98000,problem:"کمک‌فنر عقب",status:"waiting_approval",priority:"pr-normal"},
{id:"RO-00098",vehicle:"تیبا • ۳۳ج۷۷۷",km:62000,problem:"دینام — قطعه سفارش شد",status:"waiting_part",priority:"pr-high"},
{id:"RO-00095",vehicle:"پراید • ۴۴د۵۵۶",km:110000,problem:"صفحه کلاچ",status:"repair",priority:"pr-normal"},
{id:"RO-00093",vehicle:"دنا • ۱۱ه۲۲۲",km:87000,problem:"سرویس دوره‌ای + تست جاده",status:"testing",priority:"pr-low"},
{id:"REC-1405-00120",vehicle:"پژو 207 • ۹۹و۱۱۱",km:73000,problem:"تعویض روغن — آماده تحویل",status:"ready",priority:"pr-normal"}]};
async function loadDemo(){
  let d;
  try{
    const r=await fetch("./board-data.json",{cache:"no-store"});
    if(!r.ok) throw 0;
    d=await r.json();
  }catch(e){ d=BOARD_FALLBACK; }
  FLOW=d.flow; COLS=d.columns;
  CARDS=(d.cards||[]).map(c=>({...c,key:c.id}));
  render();
}
// ---------- LIVE ----------
const PRIO={low:"pr-low",normal:"pr-normal",high:"pr-high",urgent:"pr-high"};
async function loadLive(){
  const [rec,veh]=await Promise.all([
    api("receptions/?page_size=100"),
    api("vehicles/?page_size=100"),
  ]);
  const cols=[
    {id:"reception",title:"پذیرش"},{id:"diagnosis",title:"تشخیص"},
    {id:"waiting_approval",title:"منتظر تایید"},{id:"waiting_part",title:"منتظر قطعه"},
    {id:"repair",title:"تعمیر"},{id:"testing",title:"تست"},{id:"ready",title:"آماده تحویل"},
  ];
  FLOW=cols.map(c=>c.id); COLS=cols;
  VEHICLES={};
  (veh.results||[]).forEach(v=>{ VEHICLES[v.id]=v.brand+" "+v.model+(v.plate?" • "+v.plate:""); });
  const delivered=(rec.results||[]).filter(r=>r.status==="delivered").length;
  CARDS=(rec.results||[]).filter(r=>r.status!=="delivered").map(r=>({
    key:"r"+r.id, rid:r.id, id:r.number||("REC-"+r.id),
    vehicle:VEHICLES[r.vehicle]||("خودرو #"+r.vehicle),
    km:r.km, problem:r.problem, status:r.status, priority:PRIO.normal, pr:r.priority,
  }));
  CARDS.delivered=delivered;
  render();
}
async function load(){
  $("#errBox").hidden=true;
  try{
    if(TOKEN){ await loadLive(); setMode("live"); }
    else{ await loadDemo(); setMode("demo"); }
  }catch(e){ $("#errBox").hidden=false; }
}
// ---------- RENDER ----------
function colCards(id){ const q=($("#search").value||"").trim(); return CARDS.filter(c=>c.status===id&&(!q||(c.vehicle+c.problem+c.id).includes(q))); }
function render(){
  const live=MODE==="live";
  $("#subLine").textContent=COLS.length+" مرحله • "+CARDS.length+" خودرو"+(live?" • زنده":(CARDS.delivered?" • "+CARDS.delivered+" تحویل شده":" • داده نمایشی"));
  board.innerHTML="";
  COLS.forEach(col=>{
    const list=colCards(col.id);
    const el=document.createElement("div");
    el.className="column"; el.dataset.col=col.id;
    el.setAttribute("role","list"); el.setAttribute("aria-label",col.title);
    el.innerHTML='<div class="col-head">'+col.title+' <span class="n">'+list.length+"</span></div>";
    const body=document.createElement("div"); body.className="col-body";
    body.innerHTML=list.length?list.map(cardHTML).join(""):'<div class="col-empty">خالی است</div>';
    body.querySelectorAll(".card").forEach(wireCard);
    body.addEventListener("dragover",e=>{ e.preventDefault(); el.classList.add("over"); });
    body.addEventListener("dragleave",()=>el.classList.remove("over"));
    body.addEventListener("drop",e=>{ e.preventDefault(); el.classList.remove("over"); moveCard(e.dataTransfer.getData("text/plain"),col.id); });
    el.appendChild(body); board.appendChild(el);
  });
}
function cardHTML(c){
  return '<article class="card '+(c.priority||"pr-normal")+'" draggable="true" data-id="'+c.key+'" role="listitem" tabindex="0">'
    +"<strong>"+c.id+"</strong><small>"+c.vehicle+'</small><div class="km">'+Number(c.km||0).toLocaleString("en-US")+" KM</div><small>"+c.problem+"</small></article>";
}
function wireCard(el){
  el.addEventListener("dragstart",e=>{ e.dataTransfer.setData("text/plain",el.dataset.id); el.classList.add("dragging"); });
  el.addEventListener("dragend",()=>el.classList.remove("dragging"));
  el.addEventListener("click",()=>openDrawer(el.dataset.id));
  el.addEventListener("keydown",e=>{ if(e.key==="Enter") openDrawer(el.dataset.id); });
}
function idx(id){ return FLOW.indexOf(id); }
async function moveCard(key,to){
  const c=CARDS.find(x=>x.key===key); if(!c) return;
  if(MODE!=="live"){
    const d=Math.abs(idx(to)-idx(c.status));
    if(d!==1){ toast("جابه‌جایی فقط به ستون قبلی/بعدی مجاز است"); return; }
    c.status=to; render(); toast(c.id+" رفت به «"+(COLS.find(k=>k.id===to)||{}).title+"»"); return;
  }
  try{
    const r=await api("receptions/"+c.rid+"/",{method:"PATCH",body:JSON.stringify({status:to})});
    c.status=r.status; render(); toast(c.id+" رفت به «"+(COLS.find(k=>k.id===to)||{}).title+"» ✓");
  }catch(e){ toast((e&&e.detail&&e.detail[0])||"تغییر وضعیت مجاز نیست"); }
}
// ---------- DRAWER ----------
const drawer=$("#drawer"), back=$("#backdrop");
let current=null;
async function openDrawer(key){
  current=CARDS.find(x=>x.key===key); if(!current) return;
  const i=idx(current.status);
  let extra="";
  if(MODE==="live"&&current.rid){
    try{
      const ros=await api("repair-orders/?reception="+current.rid);
      const list=ros.results||[];
      extra="<p>تعمیرات مرتبط ("+list.length+"):</p>"+(list.length?list.map(r=>"<div>• "+(r.number||r.id)+" — "+r.title+" ("+r.status+")</div>").join(""):"<div>موردی نیست</div>");
    }catch(e){ extra=""; }
  }
  $("#drawerBody").innerHTML="<h2>"+current.id+"</h2><p><strong>"+current.vehicle+'</strong></p><p class="ltr">'+Number(current.km||0).toLocaleString("en-US")+" KM</p><p>"+current.problem+"</p><p>مرحله فعلی: <strong>"+((COLS.find(k=>k.id===current.status)||{}).title||"")+"</strong></p>"+extra;
  $("#movePrev").disabled=i<=0;
  $("#moveNext").disabled=i<0||i>=FLOW.length-1;
  drawer.hidden=false; back.hidden=false;
}
function closeDrawer(){ drawer.hidden=true; back.hidden=true; current=null; }
$("#drawerClose").addEventListener("click",closeDrawer);
back.addEventListener("click",closeDrawer);
$("#movePrev").addEventListener("click",async()=>{ if(!current) return; const i=idx(current.status); if(i>0){ await moveCard(current.key,FLOW[i-1]); if(current) openDrawer(current.key); } });
$("#moveNext").addEventListener("click",async()=>{ if(!current) return; const i=idx(current.status); if(i<FLOW.length-1){ await moveCard(current.key,FLOW[i+1]); if(current) openDrawer(current.key); } });
$("#deliverBtn").addEventListener("click",async()=>{
  if(!current) return;
  if(current.status!=="ready"){ toast("فقط «آماده تحویل» قابل تحویل است"); return; }
  if(MODE!=="live"){ CARDS=CARDS.filter(x=>x.key!==current.key); render(); closeDrawer(); toast("تحویل شد ✓"); return; }
  try{ await api("receptions/"+current.rid+"/",{method:"PATCH",body:JSON.stringify({status:"delivered"})}); await load(); closeDrawer(); toast("تحویل شد ✓"); }
  catch(e){ toast("خطا در تحویل"); }
});
// ---------- LOGIN ----------
$("#loginBtn").addEventListener("click",async()=>{
  const u=$("#loginUser").value.trim(), p=$("#loginPass").value;
  if(!u||!p){ toast("نام کاربری و رمز را وارد کنید"); return; }
  try{
    const r=await fetch(API+"auth/token/",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({username:u,password:p})});
    const d=await r.json();
    if(!r.ok) throw 0;
    TOKEN=d.token; localStorage.setItem("tamir_board_token",TOKEN);
    $("#loginPass").value="";
    await load(); toast("وصل شد ✓ حالت زنده");
  }catch(e){ toast(e instanceof TypeError?"سرور در دسترس نیست؛ runserver 8001 را روشن کنید":"نام کاربری یا رمز اشتباه است"); }
});
$("#logoutBtn").addEventListener("click",()=>{ TOKEN=""; localStorage.removeItem("tamir_board_token"); load(); });
// ---------- QUICK CREATE ----------
const sheet=$("#createSheet"), sback=$("#sheetBackdrop");
async function openCreate(){
  if(MODE!=="live"){ toast("اول وارد شوید تا پذیرش واقعی ثبت شود"); return; }
  try{
    const [cs,vs]=await Promise.all([api("customers/?page_size=100"),api("vehicles/?page_size=100")]);
    $("#fCustomer").innerHTML=(cs.results||[]).map(c=>'<option value="'+c.id+'">'+c.name+" ("+c.mobile+")</option>").join("");
    $("#fVehicle").innerHTML=(vs.results||[]).map(v=>'<option value="'+v.id+'">'+v.brand+" "+v.model+(v.plate?" • "+v.plate:"")+"</option>").join("");
    sheet.hidden=false; sback.hidden=false;
  }catch(e){ toast("خطا در بارگذاری لیست‌ها"); }
}
$("#newBtn").addEventListener("click",openCreate);
$("#sheetClose").addEventListener("click",()=>{ sheet.hidden=true; sback.hidden=true; });
sback.addEventListener("click",()=>{ sheet.hidden=true; sback.hidden=true; });
$("#createForm").addEventListener("submit",async e=>{
  e.preventDefault();
  const body={customer:+$("#fCustomer").value,vehicle:+$("#fVehicle").value,km:+$("#fKm").value,problem:$("#fProblem").value};
  try{ await api("receptions/",{method:"POST",body:JSON.stringify(body)}); sheet.hidden=true; sback.hidden=true; e.target.reset(); await load(); toast("پذیرش ثبت شد ✓"); }
  catch(err){ toast((err&&err.detail)||"خطا در ثبت پذیرش"); }
});
$("#search").addEventListener("input",render);
$("#retryBtn").addEventListener("click",load);
load();
})();
