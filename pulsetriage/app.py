"""PulseTriage - Micro-Downtime & Defect Triage Board
Run:  python app.py   ->  opens http://localhost:8000
"""
import http.server
import socketserver
import threading
import webbrowser

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>PulseTriage — Micro-Downtime &amp; Defect Triage Board</title>
<script src="https://cdn.tailwindcss.com/3.4.17"></script>
<script>tailwind.config={theme:{extend:{colors:{ink:'#0B2545',brand:'#1F5FBF',mid:'#5B8DEF',soft:'#DCE8FA',mist:'#F4F7FC'}}}}</script>
<style>
:root{box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
body{background:#fff;color:#0B2545;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif}
.bp{background-image:linear-gradient(#DCE8FA 1px,transparent 1px),linear-gradient(90deg,#DCE8FA 1px,transparent 1px);background-size:18px 18px}
@keyframes pr{0%{box-shadow:0 0 0 0 rgba(225,29,72,.55)}100%{box-shadow:0 0 0 16px rgba(225,29,72,0)}}
.cp{animation:pr 1.4s infinite}
.fade{animation:fd .25s ease}@keyframes fd{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
</style></head>
<body class="min-h-screen">
<div id="top"></div>
<main class="max-w-7xl mx-auto px-4 pb-10">
  <div id="kpi" class="grid grid-cols-2 lg:grid-cols-4 gap-3 mt-4"></div>
  <div class="grid lg:grid-cols-5 gap-4 mt-4">
    <section id="map" class="lg:col-span-3"></section>
    <section id="feed" class="lg:col-span-2"></section>
  </div>
</main>
<div id="modal"></div>
<div id="toast" class="fixed top-4 right-4 z-50 flex flex-col gap-2 max-w-sm"></div>
<script>
const KEY='pulsetriage.v1',SEV=['','Minor Annoyance','Degraded Performance','Blocking Work'];
const CATS=['Electrical','Mechanical/Calibration','IT/Sensor','Safety/Leak'];
const CHIPS=['Overheating','Loose connection','Unusual noise','Not powering on'];
const M={
campus:{name:'Campus Mode',sub:'Engineering Block',zones:[
['Embedded Systems Lab',[['c1a','Oscilloscope Bench #4'],['c1b','DC Power Supply #2']]],
['CNC & Workshop Bay',[['c2a','CNC Spindle Motor'],['c2b','Coolant Pump']]],
['Lecture Hall 302',[['c3a','Overhead Laser Projector'],['c3b','Smart Podium PC']]],
['Server & Network Closet',[['c4a','Core Network Switch'],['c4b','Rack Cooling Fan']]],
['Chemistry & Water Lab',[['c5a','Fume Hood Blower'],['c5b','Water Purifier Unit']]],
['Main Corridor Power Grid',[['c6a','Distribution Panel B'],['c6b','Emergency Lighting Unit']]]]},
industry:{name:'Industry Mode',sub:'Assembly Floor B',zones:[
['Robotic Welding Cell A',[['i1a','Wire Feeder'],['i1b','Welding Robot Arm']]],
['Hydraulic Press Line 2',[['i2a','Pressure Sensor #4'],['i2b','Hydraulic Pump Motor']]],
['QA Vision Inspection Station',[['i3a','Vision Camera #1'],['i3b','Reject Actuator']]],
['Conveyor Packaging Bay',[['i4a','Optical Counter'],['i4b','Belt Drive Motor']]],
['Compressor & HVAC Room',[['i5a','Air Compressor #1'],['i5b','Chiller Unit']]],
['AGV Charging Dock',[['i6a','Charging Pad 2'],['i6b','AGV Fleet Gateway']]]]}};
const ASSET={};
Object.entries(M).forEach(([m,d])=>d.zones.forEach(([z,as])=>as.forEach(([id,n])=>ASSET[id]={id,n,z,m})));
const now=()=>Date.now(),$=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const ago=t=>{const m=Math.max(1,Math.round((now()-t)/6e4));if(m<60)return m+' min';const h=Math.round(m/60);return h+' hr'+(h>1?'s':'')};

function seed(){const R=[];let k=0;
 const r=(a,cat,sev,note,min)=>R.push({id:++k,a,cat,sev,note,ts:now()-min*6e4});
 r('c3a','IT/Sensor',2,'Flickering HDMI',110);r('c3a','Electrical',3,'Shutting off after 10 mins',55);r('c3a','IT/Sensor',3,'No display',12);
 r('c1b','Electrical',1,'Overheating',70);r('c1b','Electrical',2,'Not powering on',25);
 r('c2b','Mechanical/Calibration',1,'Unusual noise',40);
 r('i2a','IT/Sensor',2,'Erratic pressure reading',100);r('i2a','IT/Sensor',2,'Loose connection',70);r('i2a','Safety/Leak',3,'Pressure spikes',35);r('i2a','IT/Sensor',3,'Line stopped by false alarm',8);
 r('i1a','Mechanical/Calibration',1,'Unusual noise',45);
 r('i4a','IT/Sensor',1,'Miscounting boxes',60);r('i4a','IT/Sensor',2,'Loose connection',20);
 return{mode:'campus',reports:R,disp:{},nextId:k+1,times:[18,21,15,19,17,20],
  resolved:[{a:'c4b',n:3,crit:true,ts:now()-180*6e4},{a:'i5b',n:4,crit:true,ts:now()-200*6e4}]}}
function load(){try{const v=JSON.parse(localStorage.getItem(KEY));if(v&&v.reports&&v.resolved)return v}catch(e){}return seed()}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}}
let S=load(),D=null,tab='all';

function stat(a){const rs=S.reports.filter(r=>r.a===a&&now()-r.ts<864e5),n=rs.length;
 const crit=n>=3||rs.filter(r=>r.sev===3).length>=2;return{rs,n,lvl:crit?'crit':n?'warn':'ok'}}
const inMode=()=>Object.values(ASSET).filter(x=>x.m===S.mode);
function add(a,cat,sev,note,secs){const b=stat(a).lvl;
 S.reports.push({id:S.nextId++,a,cat,sev,note,ts:now()});
 if(secs){S.times.push(secs);S.times=S.times.slice(-50)}
 save();return stat(a).lvl==='crit'&&b!=='crit'}
function toast(msg,kind){const el=document.createElement('div');
 el.className='fade rounded-xl px-4 py-3 text-sm font-semibold shadow-lg '+(kind==='crit'?'bg-rose-600 text-white':'bg-ink text-white');
 el.textContent=msg;$('#toast').appendChild(el);setTimeout(()=>el.remove(),kind==='crit'?6000:3000)}
const escMsg=a=>`🚨 AUTO-ESCALATED: ${ASSET[a].n} flagged as CRITICAL HOTSPOT due to repeated reports!`;

function topbar(){const modes=Object.entries(M).map(([k,d])=>`<button data-act="mode" data-v="${k}" class="px-3 sm:px-4 py-1.5 rounded-full text-sm font-semibold transition ${S.mode===k?'bg-brand text-white shadow':'text-ink hover:bg-soft'}">${d.name}<span class="hidden md:inline font-normal opacity-80"> (${d.sub})</span></button>`).join('');
 $('#top').innerHTML=`<header class="border-b border-soft bg-white sticky top-0 z-30"><div class="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center gap-3">
 <div class="flex items-center gap-2 mr-auto"><span class="w-3 h-3 rounded-full bg-brand cp" style="animation-name:none"></span>
 <div><h1 class="text-lg font-extrabold leading-none">PulseTriage</h1><p class="text-[11px] text-brand font-medium">Micro-Downtime &amp; Defect Triage Board</p></div></div>
 <div class="flex bg-mist border border-soft rounded-full p-1">${modes}</div>
 <button data-act="spike" class="px-4 py-2 rounded-lg bg-ink text-white text-sm font-semibold hover:bg-brand transition">⚡ Simulate Crowd Spike</button>
 <button data-act="reset" class="px-4 py-2 rounded-lg border border-brand text-brand text-sm font-semibold hover:bg-soft transition">↺ Reset Demo Data</button></div></header>`}

function kpi(){const as=inMode(),st=as.map(a=>stat(a.id));
 const crit=st.filter(s=>s.lvl==='crit').length,minor=st.filter(s=>s.lvl!=='crit').reduce((t,s)=>t+s.n,0);
 const avg=Math.round(S.times.reduce((a,b)=>a+b,0)/S.times.length);
 const hrs=S.resolved.filter(x=>x.crit&&ASSET[x.a].m===S.mode).length*4.5;
 const c=(l,v,s,cls='bg-white border-soft',tc='text-ink')=>`<div class="rounded-xl border ${cls} p-4 transition"><div class="text-[11px] uppercase tracking-wide font-semibold ${tc==='text-white'?'text-white/80':'text-brand'}">${l}</div><div class="text-3xl font-extrabold mt-1 ${tc}">${v}</div><div class="text-xs mt-0.5 ${tc==='text-white'?'text-white/80':'text-slate-500'}">${s}</div></div>`;
 $('#kpi').innerHTML=c('Active Critical Hotspots',crit,crit?'Technician attention needed':'All clear',crit?'bg-rose-600 border-rose-600 cp':'bg-white border-soft',crit?'text-white':'text-ink')
 +c('Open Minor Reports',minor,'Watchlist items')+c('Avg. Triage Time',avg+' sec','From tap to submit')+c('Prevented Downtime Est.',hrs+' hrs','Based on resolved hotspots')}

function map(){const d=M[S.mode],ring={ok:'border-emerald-500',warn:'border-amber-400',crit:'border-rose-600 cp'};
 const zones=d.zones.map(([z,as])=>`<div class="bp border border-brand/30 rounded-xl bg-mist p-3 min-h-[170px] flex flex-col"><div class="text-xs font-bold text-brand uppercase tracking-wide mb-2">${z}</div>
 <div class="flex-1 flex items-center justify-around gap-2">${as.map(([id,n])=>{const s=stat(id);return`<button data-asset="${id}" title="Report an issue: ${n}" class="group flex flex-col items-center gap-1.5 w-24 rounded-lg p-1 focus:outline-none focus:ring-2 focus:ring-mid">
 <span class="grid place-items-center w-12 h-12 rounded-full bg-white border-4 ${ring[s.lvl]} text-sm font-extrabold transition group-hover:scale-110">${s.n||'✓'}</span>
 <span class="text-[11px] leading-tight text-center font-semibold">${n}</span></button>`}).join('')}</div></div>`).join('');
 $('#map').innerHTML=`<div class="flex flex-wrap items-center justify-between gap-2 mb-2"><h2 class="font-bold">${d.sub} — Live Floorplan</h2>
 <div class="flex gap-3 text-xs font-medium"><span><i class="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500"></i> Healthy</span><span><i class="inline-block w-2.5 h-2.5 rounded-full bg-amber-400"></i> Watchlist</span><span><i class="inline-block w-2.5 h-2.5 rounded-full bg-rose-600"></i> Critical</span></div></div>
 <div class="grid sm:grid-cols-2 xl:grid-cols-3 gap-3">${zones}</div><p class="text-xs text-slate-500 mt-2">Tap any asset to report an issue in 3 taps.</p>`}

function card(a){const s=stat(a),A=ASSET[a],c=s.lvl==='crit',old=Math.min(...s.rs.map(r=>r.ts));
 const list=[...s.rs].sort((x,y)=>y.ts-x.ts).map(r=>`<li class="flex justify-between gap-2 py-1.5 border-t border-soft text-xs"><span><b>${esc(r.note)}</b> · ${r.cat} · ${SEV[r.sev]}</span><span class="text-slate-500 whitespace-nowrap">${ago(r.ts)} ago</span></li>`).join('');
 return`<div class="fade rounded-xl border-2 ${c?'border-rose-500 bg-rose-50':'border-soft bg-white'} p-4 mb-3">
 <div class="flex justify-between items-start gap-2"><div><div class="font-bold">${A.n}</div><div class="text-xs text-brand font-medium">${A.z}</div></div>
 <span class="text-[10px] font-extrabold px-2 py-1 rounded-full ${c?'bg-rose-600 text-white':'bg-amber-100 text-amber-800'}">${c?'🚨 CRITICAL HOTSPOT':'WATCHLIST'}</span></div>
 <div class="mt-2 inline-block text-xs font-semibold bg-white border border-soft rounded-md px-2 py-1">${s.n} report${s.n>1?'s':''} in last ${ago(old)} — Deduplicated into 1 Priority Ticket</div>
 <details class="mt-2"><summary class="cursor-pointer text-xs font-semibold text-brand">View individual reports</summary><ul class="mt-1">${list}</ul></details>
 <div class="flex gap-2 mt-3"><button data-act="dispatch" data-v="${a}" ${S.disp[a]?'disabled':''} class="flex-1 py-2 rounded-lg text-sm font-semibold ${S.disp[a]?'bg-soft text-brand':'bg-ink text-white hover:bg-brand'} transition">${S.disp[a]?'✓ Tech Dispatched':'Dispatch Tech'}</button>
 <button data-act="resolve" data-v="${a}" class="flex-1 py-2 rounded-lg text-sm font-semibold border border-brand text-brand hover:bg-soft transition">Mark Resolved</button></div></div>`}

function feed(){const ids=inMode().map(a=>a.id),st=ids.map(a=>({a,...stat(a)})).filter(s=>s.n);
 const crit=st.filter(s=>s.lvl==='crit'),warn=st.filter(s=>s.lvl!=='crit'),res=S.resolved.filter(x=>ASSET[x.a].m===S.mode);
 const tabs=[['all','All Active',st.length],['crit','🚨 Critical Hotspots Only',crit.length],['res','Resolved',res.length]].map(([k,l,n])=>`<button data-act="tab" data-v="${k}" class="px-3 py-1.5 rounded-full text-xs font-semibold border transition ${tab===k?'bg-brand text-white border-brand':'border-soft text-ink hover:bg-soft'}">${l} (${n})</button>`).join('');
 let body;
 if(tab==='res')body=res.length?res.map(x=>`<div class="rounded-xl border border-soft bg-mist p-3 mb-2 text-sm"><b>${ASSET[x.a].n}</b> <span class="text-brand">· ${ASSET[x.a].z}</span><div class="text-xs text-slate-500">✅ ${x.n} reports resolved ${ago(x.ts)} ago${x.crit?' · hotspot cleared':''}</div></div>`).join(''):'<p class="text-sm text-slate-500 py-6 text-center">No resolved tickets yet.</p>';
 else{const L=tab==='crit'?crit:[...crit,...warn.sort((x,y)=>y.n-x.n)];body=L.length?L.map(s=>card(s.a)).join(''):'<p class="text-sm text-slate-500 py-6 text-center">🎉 No active tickets. Everything is healthy.</p>'}
 $('#feed').innerHTML=`<div class="rounded-xl border border-soft p-4 bg-white"><h2 class="font-bold mb-2">Live Triage Feed</h2><div class="flex flex-wrap gap-2 mb-3">${tabs}</div><div class="max-h-[640px] overflow-y-auto pr-1">${body}</div></div>`}

function modal(){if(!D){$('#modal').innerHTML='';return}const A=ASSET[D.a];
 $('#modal').innerHTML=`<div data-act="close" class="fixed inset-0 z-40 bg-ink/40 flex items-end sm:items-center justify-center sm:p-4"><div onclick="event.stopPropagation()" class="fade w-full sm:max-w-md bg-white rounded-t-2xl sm:rounded-2xl shadow-2xl p-5 max-h-[92vh] overflow-y-auto">
 <div class="flex justify-between items-start"><div><div class="text-[11px] font-semibold uppercase text-brand">${A.z}</div><h3 class="text-lg font-extrabold">${A.n}</h3></div><button data-act="close" class="text-2xl leading-none text-slate-400 hover:text-ink" aria-label="Close">×</button></div>
 <p class="text-xs font-bold text-brand mt-4 mb-1.5">1 · What kind of issue?</p><div class="flex flex-wrap gap-2">${CATS.map(c=>`<button data-cat="${c}" class="px-3 py-1.5 rounded-full text-sm font-semibold border transition ${D.cat===c?'bg-brand text-white border-brand':'border-soft hover:bg-soft'}">${c}</button>`).join('')}</div>
 <p class="text-xs font-bold text-brand mt-4 mb-1.5">2 · How bad is it? <span id="sevl" class="ml-1 text-ink">${SEV[D.sev]}</span></p>
 <input type="range" min="1" max="3" step="1" value="${D.sev}" class="w-full accent-brand" oninput="D.sev=+this.value;$('#sevl').textContent=SEV[D.sev]">
 <div class="flex justify-between text-[10px] text-slate-500"><span>Minor</span><span>Degraded</span><span>Blocking</span></div>
 <p class="text-xs font-bold text-brand mt-4 mb-1.5">3 · Add a quick note (optional)</p>
 <div class="flex flex-wrap gap-2 mb-2">${CHIPS.map(c=>`<button data-chip="${c}" class="px-2.5 py-1 rounded-full text-xs font-medium bg-mist border border-soft hover:bg-soft">${c}</button>`).join('')}</div>
 <input id="note" maxlength="80" value="${esc(D.note)}" oninput="D.note=this.value" placeholder="One line is enough…" class="w-full border border-soft rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-mid">
 <button data-act="submit" class="w-full mt-4 py-3 rounded-lg bg-brand text-white font-bold hover:bg-ink transition">Submit Report</button></div></div>`}

function render(){topbar();kpi();map();feed();modal()}

document.addEventListener('click',e=>{
 const t=e.target.closest('[data-asset],[data-cat],[data-chip],[data-act]');if(!t)return;
 if(t.dataset.asset){D={a:t.dataset.asset,cat:CATS[0],sev:1,note:'',t0:now()};return modal()}
 if(t.dataset.cat){D.cat=t.dataset.cat;return modal()}
 if(t.dataset.chip){D.note=t.dataset.chip;return modal()}
 const act=t.dataset.act,v=t.dataset.v;
 if(act==='close'){D=null;return modal()}
 if(act==='submit'){const secs=Math.min(120,Math.max(3,Math.round((now()-D.t0)/1000)));
  const a=D.a,esc_=add(a,D.cat,D.sev,D.note.trim()||'No note',secs);D=null;
  esc_?toast(escMsg(a),'crit'):toast('✓ Report logged for '+ASSET[a].n);return render()}
 if(act==='mode'){S.mode=v;D=null;save()}
 if(act==='tab')tab=v;
 if(act==='dispatch'){S.disp[v]=true;save();toast('🛠 Technician dispatched to '+ASSET[v].n)}
 if(act==='resolve'){const s=stat(v);S.resolved.unshift({a:v,n:s.n,crit:s.lvl==='crit',ts:now()});S.reports=S.reports.filter(r=>r.a!==v);delete S.disp[v];save();toast('✅ '+ASSET[v].n+' resolved — back to Healthy')}
 if(act==='reset'){const m=S.mode;S=seed();S.mode=m;save();tab='all';toast('Demo data reset')}
 if(act==='spike'){const as=inMode(),pick=as.find(x=>stat(x.id).lvl==='warn')||as.find(x=>stat(x.id).lvl==='ok');
  add(pick.id,'Electrical',2,'Unusual noise',null);const esc_=add(pick.id,'Electrical',3,'Not powering on',null);
  esc_?toast(escMsg(pick.id),'crit'):toast('2 rapid reports added to '+pick.n)}
 render()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&D){D=null;modal()}});
render();
</script></body></html>
'''


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass  # keep the terminal clean


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    for port in range(8001, 8010):
        try:
            server = Server(("", port), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("Ports 8001-8009 are all busy. Close other servers and retry.")

    url = f"http://localhost:{port}"
    print(f"PulseTriage running at {url}  (press Ctrl+C to stop)")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    main()
