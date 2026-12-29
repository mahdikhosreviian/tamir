(()=>{ "use strict";
const $=s=>document.querySelector(s);
const toastEl=$("#toast");
const API="http://127.0.0.1:8001/api/v1/";
let MODE="demo", TOKEN=localStorage.getItem("tamir_dash_token")||"";
function toast(m){ toastEl.textContent=m; toastEl.hidden=false; clearTimeout(toast._t); toast._t=setTimeout(()=>toastEl.hidden=true,3000); }
const faN=v=>Number(v||0).toLocaleString("fa-IR");
const faM=v=>faN(v)+" تومان";
const empty=t=>'<div class="empty">'+t+"</div>";
const FALLBACK={user:{name:"مالک",role:"owner"},
kpis:{cars_in_shop:6,active_repairs:4,waiting_diagnosis:2,waiting_part:1,waiting_approval:2,ready_delivery:1,income_today:12500000,received_today:9000000,new_debt_today:3500000,expense_today:1800000,profit_today:7200000},
waiting_approval_list:[{id:"RO-00101",vehicle:"پژو 206 • ۱۲الف۳۴۵",title:"تعویض لنت جلو",total:2400000},{id:"RO-00102",vehicle:"سمند • ۷۸ب۹۱۰",title:"کمک‌فنر عقب",total:5100000}],
waiting_part_list:[{id:"RO-00098",vehicle:"تیبا • ۳۳ج۷۷۷",part:"دینام",status:"سفارش شد"}],
ready_list:[{id:"REC-1405-00120",vehicle:"پژو 206 • ۱۲الف۳۴۵",total:2400000,paid:2400000}],
recent_invoices:[{no:"INV-0091",customer:"علی رضایی",total:4350000,status:"paid"},{no:"INV-0090",customer:"مریم کریمی",total:1870000,status:"unpaid"},{no:"INV-0089",customer:"جواد محمدی",total:9200000,status:"partial"}],
low_stock:[]};
function headers(){ const h={"Content-Type":"application/json"}; if(TOKEN) h.Authorization="Token "+TOKEN; return h; }
async function api(path){
  const r=await fetch(API+path,{headers:headers()});
  if(r.status===401){ setMode("demo"); toast("توکن نامعتبر است؛ حالت نمایشی"); throw 0; }
  const d=await r.json().catch(()=>({}));
  if(!r.ok) throw d;
  return d;
}
function setMode(m){
  MODE=m;
  const pill=$("#modePill");
  if(pill){ pill.textContent=m==="live"?"● زنده (API)":"○ نمایشی"; pill.className="mode-pill "+m; }
  const lb=$("#loginBar"); if(lb) lb.hidden=m==="live";
  const lo=$("#logoutBtn"); if(lo) lo.hidden=m!=="live";
  const dn=$("#demoNote"); if(dn) dn.hidden=m!=="demo";
  const ln=$("#liveNote"); if(ln) ln.hidden=m!=="live";
}
const get=(p)=>api(p).catch(()=>null);
async function loadLive(){
  const [fin,rec,ros,est,inv,stk,veh]=await Promise.all([
    get("finance/summary/"),get("receptions/?page_size=100"),get("repair-orders/?page_size=100"),
    get("panel/estimates/?page_size=50"),get("finance/invoices/?page_size=5"),
    get("inventory/parts/?low=1"),get("vehicles/?page_size=200"),
  ]);
  if(!fin||!rec) throw 0;
  const R=rec.results||[], O=ros?ros.results||[]:[];
  const inShop=R.filter(r=>r.status!=="delivered").length;
  const cnt=s=>R.filter(r=>r.status===s).length;
  const active=O.filter(o=>["waiting","in_progress","waiting_part","done","testing"].includes(o.status)).length;
  const today=new Date().toISOString().slice(0,10);
  let newDebt=0;
  try{ const all=await get("finance/invoices/?page_size=100"); (all.results||[]).forEach(i=>{ if((i.created_at||"").slice(0,10)===today) newDebt+=(i.total-(i.paid_amount||0)); }); }catch(e){}
  const vmap={}; (veh?veh.results||[]:[]).forEach(v=>{ vmap[v.id]=v.brand+" "+v.model+(v.plate?" • "+v.plate:""); });
  const vlabel=id=>vmap[id]||("خودرو #"+id);
  const data={
    user:{name:"مالک"},
    kpis:{cars_in_shop:inShop,active_repairs:active,waiting_diagnosis:cnt("diagnosis"),waiting_part:cnt("waiting_part"),waiting_approval:cnt("waiting_approval"),ready_delivery:cnt("ready"),
      income_today:fin.received_today,received_today:fin.received_today,new_debt_today:newDebt,expense_today:fin.expense_today,profit_today:fin.profit_today},
    waiting_approval_list:(est?est.results||[]:[]).filter(e=>e.status==="pending").slice(0,5).map(e=>({id:"EST-"+e.id,vehicle:vlabel(e.vehicle),title:((e.lines||[])[0]||{}).title||"برآورد",total:e.total})),
    waiting_part_list:O.filter(o=>o.status==="waiting_part").slice(0,5).map(o=>({id:o.number||("RO-"+o.id),vehicle:vlabel(o.vehicle),part:o.title,status:"منتظر قطعه"})),
    ready_list:R.filter(r=>r.status==="ready").slice(0,5).map(r=>({id:r.number||("REC-"+r.id),vehicle:vlabel(r.vehicle),total:0,paid:0})),
    recent_invoices:(inv?inv.results||[]:[]).map(i=>({no:i.number||("INV-"+i.id),customer:"",total:i.total,status:i.balance===0?"paid":(i.paid_amount>0?"partial":"unpaid")})),
    low_stock:(stk?stk.results||[]:[]).map(p=>({name:p.name,stock:p.stock})),
  };
  render(data);
}
async function load(){
  $("#errBanner").hidden=true;
  try{
    if(TOKEN){ await loadLive(); setMode("live"); }
    else{ render(FALLBACK); setMode("demo"); }
  }catch(e){ render(FALLBACK); setMode("demo"); }
}
function render(d){
  $("#hello").textContent="سلام "+((d.user&&d.user.name)||"")+" 👋";
  const k=d.kpis||{};
  const cards=[
    ["خودروهای داخل تعمیرگاه",faN(k.cars_in_shop),""],
    ["تعمیرات فعال",faN(k.active_repairs),""],
    ["منتظر تشخیص",faN(k.waiting_diagnosis),"alert"],
    ["منتظر قطعه",faN(k.waiting_part),"alert"],
    ["منتظر تایید مشتری",faN(k.waiting_approval),"alert"],
    ["آماده تحویل",faN(k.ready_delivery),"bad"],
    ["درآمد امروز",faM(k.income_today),"money"],
    ["دریافتی امروز",faM(k.received_today),"money"],
    ["بدهی جدید امروز",faM(k.new_debt_today),"money"],
    ["هزینه امروز",faM(k.expense_today),"money"],
    ["سود تقریبی امروز",faM(k.profit_today),"money"],
  ];
  $("#kpiGrid").innerHTML=cards.map(c=>'<div class="kpi '+c[2]+'"><small>'+c[0]+"</small><strong>"+c[1]+"</strong></div>").join("");
  const ap=d.waiting_approval_list||[];
  $("#approvalCount").textContent=faN(ap.length);
  $("#approvalList").innerHTML=ap.length?ap.map(a=>'<div class="row"><div><strong>'+a.id+"</strong><small>"+a.vehicle+" • "+a.title+'</small></div><strong>'+faM(a.total)+"</strong></div>").join(""):empty("موردی در انتظار تایید نیست. 🎉");
  const pt=d.waiting_part_list||[];
  $("#partCount").textContent=faN(pt.length);
  $("#partList").innerHTML=pt.length?pt.map(a=>'<div class="row"><div><strong>'+a.id+"</strong><small>"+a.vehicle+" • قطعه: "+a.part+'</small></div><strong>'+a.status+"</strong></div>").join(""):empty("همه قطعات تامین شده است.");
  const rd=d.ready_list||[];
  $("#readyCount").textContent=faN(rd.length);
  $("#readyList").innerHTML=rd.length?rd.map(a=>'<div class="row"><div><strong>'+a.id+"</strong><small>"+a.vehicle+'</small></div><strong class="st-ok">'+faM(a.total)+"</strong></div>").join(""):empty("خودروی آماده تحویل وجود ندارد.");
  const iv=d.recent_invoices||[];
  const st={paid:["وصول شده","st-ok"],partial:["جزئی","st-warn"],unpaid:["باز","st-bad"]};
  $("#invoiceList").innerHTML=iv.length?iv.map(i=>{const s=st[i.status]||[i.status,""];return '<div class="row"><div><strong>'+i.no+"</strong><small>"+i.customer+'</small></div><div><strong>'+faM(i.total)+'</strong> <span class="'+s[1]+'">'+s[0]+"</span></div></div>";}).join(""):empty("هنوز فاکتوری ثبت نشده است.");
  const ls=d.low_stock||[];
  $("#stockBox").innerHTML=ls.length?ls.map(s=>'<div class="row"><div>'+s.name+'</div><strong class="st-bad">'+faN(s.stock)+"</strong></div>").join(""):'<div class="empty">موجودی انبار در وضعیت عادی است. ✅</div>';
}
$("#retryBtn").addEventListener("click",load);
// quick sheet
const sheet=$("#quickSheet"), back=$("#sheetBackdrop");
function openSheet(){ sheet.hidden=false; back.hidden=false; }
function closeSheet(){ sheet.hidden=true; back.hidden=true; }
$("#quickBtn").addEventListener("click",openSheet);
$("#fabBtn").addEventListener("click",openSheet);
$("#sheetClose").addEventListener("click",closeSheet);
back.addEventListener("click",closeSheet);
const actionForm=$("#actionForm");
function needLive(){ if(MODE!=="live"){ toast("اول وارد شوید (حالت زنده)"); return true; } return false; }
async function opts(path){ const d=await api(path).catch(()=>null); return (d&&d.results)||[]; }
function field(n,label,req,type,extra){
  return '<label>'+label+'<input name="'+n+'" type="'+(type||"text")+'"'+(req?" required":"")+(extra||"")+"></label>";
}
function sel(n,label,options){
  return '<label>'+label+'<select name="'+n+'" required>'+options.map(o=>'<option value="'+o[0]+'">'+o[1]+"</option>").join("")+"</select></label>";
}
async function runAction(act){
  actionForm.innerHTML="";
  if(act==="reception"||act==="repair"){ location.href="../board/index.html"; return; }
  if(needLive()) return;
  let html="", url="", okMsg="";
  if(act==="customer"){
    html=field("name","نام",1)+field("mobile","موبایل",1); url="customers/"; okMsg="مشتری ثبت شد ✓";
  }else if(act==="vehicle"){
    const cs=await opts("customers/?page_size=200");
    if(!cs.length){ toast("اول مشتری ثبت کنید"); return; }
    html=sel("customer","مشتری",cs.map(c=>[c.id,c.name+" ("+c.mobile+")"]))+field("brand","برند",1)+field("model","مدل",1)+field("plate","پلاک",0);
    url="vehicles/"; okMsg="خودرو ثبت شد ✓";
  }else if(act==="part"){
    html=field("name","نام قطعه",1)+field("sale_price","قیمت فروش",1)+field("min_stock","حداقل موجودی",0);
    url="inventory/parts/"; okMsg="قطعه ثبت شد ✓";
  }else if(act==="payment"){
    const iv=await opts("finance/invoices/?page_size=100");
    const open=iv.filter(i=>i.balance>0);
    if(!open.length){ toast("فاکتور بازی وجود ندارد"); return; }
    html=sel("invoice","فاکتور",open.map(i=>[(i.number?"":"")+i.id,(i.number||("INV-"+i.id))+" — مانده "+faM(i.balance)]))+field("amount","مبلغ",1)+sel("method","روش",[["card","کارت"],["cash","نقد"],["transfer","انتقال"],["online","آنلاین"]]);
    url="finance/payments/"; okMsg="پرداخت ثبت شد ✓";
  }else if(act==="appointment"){
    const cs=await opts("customers/?page_size=200");
    if(!cs.length){ toast("اول مشتری ثبت کنید"); return; }
    html=sel("customer","مشتری",cs.map(c=>[c.id,c.name]))+sel("service","خدمت",[["periodic","سرویس دوره‌ای"],["diag","دیاگ"],["brake","ترمز"],["electrical","برق"],["ac","کولر"],["general","تعمیر عمومی"]])+field("date","تاریخ",1,"date")+field("time","ساعت",1,"time");
    url="appointments/"; okMsg="نوبت ثبت شد ✓";
  }
  actionForm.innerHTML='<form class="qform" id="qForm">'+html+'<button class="btn btn-primary" type="submit">ثبت</button></form>';
  $("#qForm").addEventListener("submit",async e=>{
    e.preventDefault();
    const body={};
    new FormData(e.target).forEach((v,k)=>{ body[k]=v; });
    try{ await api(url,{method:"POST",body:JSON.stringify(body)}); actionForm.innerHTML=""; closeSheet(); await load(); toast(okMsg); }
    catch(err){ toast((err&&err.detail)||"خطا در ثبت"); }
  });
}
document.querySelectorAll("#actionGrid button").forEach(b=>b.addEventListener("click",()=>runAction(b.dataset.act)));
// login / logout
const loginBtn=$("#loginBtn");
if(loginBtn) loginBtn.addEventListener("click",async()=>{
  const u=$("#loginUser").value.trim(), p=$("#loginPass").value;
  if(!u||!p){ toast("نام کاربری و رمز را وارد کنید"); return; }
  try{
    const r=await fetch(API+"auth/token/",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({username:u,password:p})});
    const d=await r.json();
    if(!r.ok) throw 0;
    TOKEN=d.token; localStorage.setItem("tamir_dash_token",TOKEN);
    $("#loginPass").value="";
    await load(); toast("وصل شد ✓ حالت زنده");
  }catch(e){ toast(e instanceof TypeError?"سرور در دسترس نیست؛ runserver 8001 را روشن کنید":"نام کاربری یا رمز اشتباه است"); }
});
const logoutBtn=$("#logoutBtn");
if(logoutBtn) logoutBtn.addEventListener("click",()=>{ TOKEN=""; localStorage.removeItem("tamir_dash_token"); load(); });
document.querySelectorAll("[data-soon]").forEach(a=>a.addEventListener("click",e=>{ e.preventDefault(); openSide(false); toast("«"+a.dataset.soon+"» به‌زودی وصل می‌شود"); }));
load();
})();
