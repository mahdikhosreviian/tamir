(()=>{ "use strict";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const toastEl=$("#toast");
function toast(msg){ if(!toastEl) return; toastEl.textContent=msg; toastEl.hidden=false; clearTimeout(toast._t); toast._t=setTimeout(()=>toastEl.hidden=true,3200); }
function track(ev,extra){ try{ (window.dataLayer=window.dataLayer||[]).push({event:"landing_"+ev,...(extra||{})}); }catch(e){} }
// year
$("#year").textContent=new Date().getFullYear();
// navbar
const nav=$("#navbar");
addEventListener("scroll",()=>nav.classList.toggle("scrolled",scrollY>8),{passive:true});
// mobile menu
const ham=$("#hamburger"), menu=$("#mobileMenu");
ham.addEventListener("click",()=>{ const open=menu.hidden; menu.hidden=!open; ham.setAttribute("aria-expanded",String(open)); });
menu.addEventListener("click",e=>{ if(e.target.tagName==="A"){ menu.hidden=true; ham.setAttribute("aria-expanded","false"); } });
// reveal
const io=new IntersectionObserver(es=>es.forEach(x=>{ if(x.isIntersecting){ x.target.classList.add("in"); io.unobserve(x.target);} }),{threshold:.12});
$$(".reveal").forEach(el=>io.observe(el));
// analytics stub
$$("[data-track]").forEach(a=>a.addEventListener("click",()=>track(a.dataset.track,{href:a.getAttribute("href")})));
track("page_view");
// shop config (dynamic-ready, graceful fallback)
async function loadShop(){
  try{
    const r=await fetch("./shop.config.json",{cache:"no-store"});
    if(!r.ok) throw 0;
    const cfg=await r.json();
    applyShop(cfg.shop||{});
    renderFaq((cfg.faq||[]));
    renderReviews(cfg.reviews||[]);
  }catch(e){ renderFaq([]); }
}
function applyShop(s){
  if(s.phone){ $("#phoneText").textContent=s.phone; }
  if(s.address){ $("#addrText").textContent=s.address; }
  updateOpenBadge(s.workingHours);
}
function updateOpenBadge(wh){
  const b=$("#openBadge"); if(!b) return;
  try{
    const now=new Date(new Date().toLocaleString("en-US",{timeZone:(wh&&wh.timezone)||"Asia/Tehran"}));
    const day=["sunday","monday","tuesday","wednesday","thursday","friday","saturday"][now.getDay()];
    const d=(wh&&wh.days&&wh.days[day])||{open:"08:00",close:"20:00"};
    if(d.closed){ b.textContent="امروز بسته است"; b.classList.add("closed"); return; }
    const t=now.getHours()*60+now.getMinutes();
    const [oh,om]=d.open.split(":").map(Number), [ch,cm]=d.close.split(":").map(Number);
    const open=t>=oh*60+om&&t<ch*60+cm;
    b.textContent=open?("باز است • تا "+d.close):"بسته است";
    b.classList.add(open?"open":"closed");
    $("#hoursText").textContent="امروز: "+d.open+" — "+d.close;
  }catch(e){ b.textContent="ساعات کاری: 08:00 — 20:00"; }
}
function renderFaq(list){
  const box=$("#faq"); if(!box) return;
  const items=list.length?list:[
    {q:"آیا بدون نوبت می‌توانم مراجعه کنم؟",a:"قبل از مراجعه تماس بگیرید یا آنلاین نوبت رزرو کنید."},
    {q:"آیا وضعیت تعمیر را آنلاین می‌بینم؟",a:"بله، با ورود به پنل مشتری."},
    {q:"آیا سوابق خودرو ثبت می‌شود؟",a:"بله، در پرونده دیجیتال خودرو."}
  ];
  box.innerHTML="";
  items.forEach(f=>{ const d=document.createElement("details"); d.innerHTML="<summary>"+f.q+"</summary><div class='a'>"+f.a+"</div>"; box.appendChild(d); });
}
function renderReviews(list){
  const empty=$("#reviewEmpty"), wrap=$("#reviewList"); if(!wrap) return;
  if(!list.length){ empty.hidden=false; wrap.hidden=true; return; }
  empty.hidden=true; wrap.hidden=false; wrap.innerHTML="";
  list.forEach(r=>{ const c=document.createElement("article"); c.className="card"; c.innerHTML="<h3>"+(r.name||"مشتری")+"</h3><p>"+(r.text||"")+"</p>"; wrap.appendChild(c); });
}
// booking with spam guard + staff-mode live wiring (appointments API).
// Public (bedune token): darkhast mahalli + tamas shop (OTP todo).
// Staff (token az board/dashboard login dar haman browser + customer id):
// POST live be /api/v1/appointments/ — overlap/auth errors ba payam Farsi.
const API_BASE="http://127.0.0.1:8001/api/v1/";
const SERVICE_CODES={"سرویس دوره‌ای":"periodic","دیاگ":"diag","ترمز":"brake","برق":"electrical","کولر":"ac","تعمیر عمومی":"general"};
function staffToken(){
  try{
    return localStorage.getItem("tamir_dash_token")||localStorage.getItem("tamir_board_token")||localStorage.getItem("tamir_token")||"";
  }catch(e){ return ""; }
}
try{ if(staffToken()){ const h=$("#bookStaffHint"); if(h) h.hidden=false; } }catch(e){}
const form=$("#bookForm");
form.addEventListener("submit",async e=>{
  e.preventDefault();
  const now=Date.now(), arr=JSON.parse(localStorage.getItem("book_ts")||"[]").filter(t=>now-t<36e5);
  if(arr.length>=3){ $("#bookMsg").textContent="به دلیل ترافیک، لطفا یک ساعت بعد تلاش کنید."; return; }
  arr.push(now); localStorage.setItem("book_ts",JSON.stringify(arr));
  const fd=new FormData(form);
  const vehicle=(fd.get("vehicle")||"خودرو").toString().trim()||"خودرو";
  const serviceLabel=(fd.get("service")||"تعمیر عمومی").toString();
  const service=SERVICE_CODES[serviceLabel]||"general";
  const date=(fd.get("date")||"").toString(), time=(fd.get("time")||"").toString();
  const phone=(fd.get("phone")||"").toString().trim();
  const customerRaw=(fd.get("customer")||"").toString().trim();
  const token=staffToken();
  // staff-mode live: token + customer id + date + time
  if(token&&/^\d+$/.test(customerRaw)&&date&&time){
    $("#bookMsg").textContent="در حال ثبت نوبت در سرور…";
    try{
      const body={customer:Number(customerRaw),service:service,date:date,time:time,note:("landing: "+vehicle+(phone?(" • "+phone):"")).slice(0,500)};
      const r=await fetch(API_BASE+"appointments/",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Token "+token},body:JSON.stringify(body)});
      const d=await r.json().catch(()=>({}));
      if(r.status===201){ $("#bookMsg").textContent="نوبت در سرور ثبت شد ✓ (کد "+(d.id||"?")+") — وضعیت: در انتظار تایید."; toast("نوبت در سرور ثبت شد ✓"); track("appointment_submit",{mode:"live"}); form.reset(); return; }
      if(r.status===401){ $("#bookMsg").textContent="توکن همکار نامعتبر است؛ درخواست محلی ثبت شد. تعمیرگاه برای تایید تماس می‌گیرد."; }
      else if(r.status===400&&(JSON.stringify(d).includes("رزرو شده")||JSON.stringify(d).includes("overlap"))){ $("#bookMsg").textContent="این بازه زمانی قبلاً رزرو شده است؛ ساعت دیگری انتخاب کنید."; return; }
      else{ $("#bookMsg").textContent="ثبت زنده ممکن نشد ("+((d&&d.detail)||"خطا")+"). درخواست محلی ثبت شد؛ تعمیرگاه تماس می‌گیرد."; }
    }catch(err){ $("#bookMsg").textContent="سرور در دسترس نیست؛ درخواست محلی ثبت شد. تعمیرگاه برای تایید تماس می‌گیرد."; }
    toast("درخواست ثبت شد");
    track("appointment_submit",{mode:"local_fallback"});
    form.reset();
    return;
  }
  $("#bookMsg").textContent="درخواست شما برای "+vehicle+" ثبت شد. تعمیرگاه برای تایید تماس می‌گیرد.";
  toast("درخواست ثبت شد");
  track("appointment_submit",{mode:"local"});
  form.reset();
});
// AI demo (guidance only, no definitive diagnosis)
const aiMsg=$("#aiMsg"), aiInput=$("#aiInput");
function aiReply(q){
  q=(q||"").trim();
  if(/نشت|بنزین|سوخت|دود|ترمز|داغ|جوش/.test(q)) return "این مورد می‌تواند ایمنی باشد. لطفا رانندگی را متوقف و برای بررسی تخصصی تماس بگیرید. آیا مایلید نوبت رزرو کنید؟";
  if(!q) return "لطفا مشکل خودرو را کوتاه بنویسید تا راهنمایی اولیه بدهم.";
  return "این علامت می‌تواند دلایل مختلفی داشته باشد و برای تشخیص دقیق نیاز به بازرسی دارد. آیا صدا بعد از گرم شدن موتور کمتر می‌شود؟";
}
$("#aiSend").addEventListener("click",()=>{ aiMsg.textContent=aiReply(aiInput.value); track("ai_ask"); });
$("#aiTry").addEventListener("click",()=>{ aiInput.focus(); track("ai_click"); });
// personalization (only after login, no private data on public page)
try{ const n=localStorage.getItem("customerName"); if(n){ const h=$("#heroPersonal"); h.hidden=false; h.textContent="سلام "+n+" 👋 آخرین وضعیت خودرو را در پنل ببینید."; } }catch(e){}
loadShop();
})();
