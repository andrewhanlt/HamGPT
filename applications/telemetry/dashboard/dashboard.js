"use strict";
const $=id=>document.getElementById(id), nav=document.querySelector("nav");
const pages=["Overview","NVIDIA GPU","Intel GPU","CPU","Memory","Cooling","Storage","Network","Processes","AI inference","Infrastructure","History","All sensors"];
const metrics={gpu_utilization:["GPU load","%"],gpu_temperature:["GPU temperature","°C"],gpu_power:["Board power","W"],gpu_fan:["GPU fan","%"],vram_used:["VRAM","MiB"],cpu_utilization:["CPU load","%"],cpu_temperature:["CPU package","°C"],ram_percent:["RAM","%"],read:["Disk read","B/s"],write:["Disk write","B/s"],down:["Download","B/s"],up:["Upload","B/s"]};
let page=0,data={},recent=[],archive=[],paused=false,connected=false,sort={},plots=[],stamp=0,received=0,loading=false;
const mint="#63e6c2",blue="#86baff",gold="#ffc579",purple="#bb9cfb",num=Number.isFinite;
const list=x=>Array.isArray(x)?x:[];
const esc=x=>String(x??"—").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const fmt=(x,u="",n=1)=>num(x)?x.toLocaleString(undefined,{maximumFractionDigits:n})+(u?" "+u:""):"—";
const temp=x=>num(x)&&$("unit").value==="F"?x*1.8+32:x;
const deg=()=>"°"+$("unit").value;
const date=x=>new Date(x).toLocaleString();
const pct=(x,y)=>num(x)&&y>0?x/y*100:null;
const speed=x=>num(x)?(x>=1048576?fmt(x/1048576,"MiB/s",2):fmt(x/1024,"KiB/s")):"—";
const show=(k,v)=>metrics[k][1]==="°C"?fmt(temp(v),deg()):metrics[k][1]==="B/s"?speed(v):fmt(v,metrics[k][1]);
const panel=(title,html)=>"<article><h2>"+esc(title)+"</h2>"+html+"</article>";
const grid=(...cards)=>'<div class="grid">'+cards.join("")+'</div>';
function card(label,value,p,detail="",color=mint){
 return '<article><div class="caption">'+esc(label)+'</div><b>'+esc(value)+'</b>'+(num(p)?'<div class="track"><i style="background:'+color+';width:'+Math.min(100,Math.max(0,p))+'%"></i></div>':"")+'<footer>'+esc(detail)+'</footer></article>';
}
function table(title,headers,rows,by=0,dir=1){
 let [idx,order]=sort[title]||[by,dir],term=$("filter").value.toLowerCase();
 let arr=rows.filter(r=>!term||r.join(" ").toLowerCase().includes(term));
 const coll=new Intl.Collator(undefined,{numeric:true});
 arr.sort((a,b)=>order*(num(a[idx])&&num(b[idx])?a[idx]-b[idx]:coll.compare(a[idx]??"",b[idx]??"")));
 return panel(title+" · "+arr.length,'<div class="scroll" data-table="'+esc(title)+'"><table><thead><tr>'+headers.map((h,i)=>'<th data-col="'+i+'" data-dir="'+(i===idx?-order:1)+'">'+esc(h)+(idx===i?(order>0?" ↑":" ↓"):"")+'</th>').join("")+'</tr></thead><tbody>'+arr.map(row=>"<tr>"+row.map(x=>"<td>"+esc(x===""?null:x)+"</td>").join("")+"</tr>").join("")+'</tbody></table>'+(arr.length?"":"<p>No matching readings available.</p>")+"</div>");
}
$("view").onclick=e=>{
 const th=e.target.closest("th");if(!th)return;
 sort[th.closest(".scroll").dataset.table]=[+th.dataset.col,+th.dataset.dir];render();
};
function flatten(node,path=[],rows=[]){
 if(!node)return rows;
 if(node.Children?.length)node.Children.forEach(n=>flatten(n,[...path,node.Text],rows));
 else if(node.SensorId||node.Value||node.Min){
  const raw=[node.Value,node.Min,node.Max],unit=String(raw.find(v=>v&&/\d/.test(v))||"").replace(/^[\s\d.,+-]+/,"");
  const conv=v=>typeof v==="string"&&/°C/.test(v)&&$("unit").value==="F"?fmt(temp(parseFloat(v.replace(",","."))),deg()):v;
  rows.push([path.slice(2,-1).join(" / "),path.at(-1),node.Text,...raw.map(conv),unit==="°C"?deg():unit,node.SensorId??node.id]);
 }
 return rows;
}
function graph(key,rows,seconds,color=mint){
 const vals=rows.map(r=>r[key]).filter(num);
 let min=Infinity,max=-Infinity,sum=0;
 for(const v of vals){min=Math.min(min,v);max=Math.max(max,v);sum+=v}
 plots.push({key,rows,seconds,color});
 return panel(metrics[key][0]+"  ·  "+show(key,rows.at(-1)?.[key]),'<canvas aria-label="'+metrics[key][0]+'"></canvas><footer>'+(vals.length?"Min "+show(key,min)+"　 Avg "+show(key,sum/vals.length)+"　 Max "+show(key,max):"Waiting for readings")+"</footer>");
}
function draw(c,{key,rows,seconds,color}){
 const w=c.clientWidth,h=c.clientHeight,r=devicePixelRatio||1;
 c.width=w*r;c.height=h*r;
 const ctx=c.getContext("2d");ctx.scale(r,r);ctx.font="11px system-ui";
 let end=Date.parse(data.timestamp)||Date.now(),start=end-seconds*1000;
 const points=rows.map(x=>[Date.parse(x.timestamp),metrics[key][1]==="°C"?temp(x[key]):x[key]]);
 let top=metrics[key][1]==="%"?100:1,bottom=0;
 for(const [,v] of points)if(num(v)){top=Math.max(top,v);bottom=Math.min(bottom,v)}
 const x=t=>55+(w-58)*(t-start)/(end-start),y=v=>10+(h-40)*(top-v)/(top-bottom);
 ctx.strokeStyle="#283445";ctx.fillStyle="#9cacc0";
 for(let i=0;i<=4;i++){
  const v=bottom+(top-bottom)*i/4;
  ctx.fillText(new Intl.NumberFormat("en",{notation:"compact",maximumFractionDigits:1}).format(v),0,y(v)+4);
  ctx.beginPath();ctx.moveTo(54,y(v));ctx.lineTo(w,y(v));ctx.stroke();
 }
 const label=t=>seconds>=86400?new Date(t).toLocaleDateString():new Date(t).toLocaleTimeString();
 ctx.fillText(label(start),53,h-6);ctx.textAlign="right";ctx.fillText(label(end),w,h-6);
 ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();let last=0;
 for(const [t,v] of points){
  if(t<start||!num(v)){last=0;continue}
  if(t-last>(seconds>604800?650000:seconds>86400?265000:seconds>3600?25000:3500))ctx.moveTo(x(t),y(v));else ctx.lineTo(x(t),y(v));
  last=t;
 }
 ctx.stroke();
 if(last&&last===points.at(-1)[0]){ctx.fillStyle=color;ctx.beginPath();ctx.arc(x(last),y(points.at(-1)[1]),3,0,7);ctx.fill()}
}
function render(){
 plots=[];
 const d=data,s=d.system||{},g=list(d.nvidia)[0]||{},m=d.metrics||{},a=flatten(d.hardware_sensors);
 const sensors=rows=>table("Sensor readings",["Hardware","Category","Sensor","Current","Min","Max","Unit","Identifier"],rows);
 const gpu=card("GPU utilization",fmt(m.gpu_utilization,"%"),m.gpu_utilization,g.name||"NVIDIA",mint);
 const vram=pct(m.vram_used,g["memory.total"]);
 const memory=card("VRAM used",fmt(num(m.vram_used)?m.vram_used/1024:NaN,"GiB",2),vram,fmt(num(g["memory.free"])?g["memory.free"]/1024:NaN,"GiB free",2),blue);
 const power=card("Board power",fmt(m.gpu_power,"W"),pct(m.gpu_power,g["power.limit"]),fmt(g["power.limit"],"W limit"),gold);
 const heat=card("GPU temperature",show("gpu_temperature",m.gpu_temperature),m.gpu_temperature,"Fan  "+fmt(m.gpu_fan,"%"),purple);
 const cpu=card("CPU utilization",fmt(s.cpu_percent,"%"),s.cpu_percent,(s.logical_processors??"—")+" threads");
 const ram=card("Physical memory",fmt(s.ram_percent,"%"),s.ram_percent,fmt(s.ram_used_gb,"GiB used"),blue);
 const pkg=a.find(r=>r[2]==="CPU Package"&&/Power/i.test(r[1]))?.[3];
 const thermal=card("CPU package",show("cpu_temperature",m.cpu_temperature),m.cpu_temperature,pkg||"Power unavailable",gold);
 const drives=list(d.drives),o=d.ollama||{},procs=list(d.processes);
 const errors=Object.entries(d.errors||{}),warn=errors.map(([k,v])=>k+" · "+v);
 if(m.gpu_temperature>=+$("hot").value)warn.push("GPU temperature high");
 if(m.cpu_temperature>=+$("warm").value)warn.push("CPU temperature high");
 if(vram>=+$("high").value)warn.push("VRAM threshold reached");
 $("notice").textContent=warn.join("   |   ");
 $("host").textContent=d.host||"TELEMETRY";
 $("meta").textContent=d.timestamp?date(d.timestamp)+"   ·   "+fmt(d.collection_time_ms,"ms")+" collection   ·   "+fmt(s.uptime_seconds/3600,"h uptime")+"   ·   Ollama "+(o.online?"online":"offline"):"Waiting for telemetry";
 const net=grid(card("Download",speed(s.down),null,"All interfaces"),card("Upload",speed(s.up)),card("Disk read",speed(s.read)),card("Disk write",speed(s.write)));
 const gp=()=>list(d.driver).map(x=>table(x.name+" processes",["PID","Name","Type","VRAM"],x.processes)).join("");
 let html="";
 switch(page){
 case 0:
 html=grid(gpu,memory,power,heat,cpu,ram,thermal,card("Volume "+(drives[0]?.[0]||""),fmt(drives[0]?.[1],"%"),drives[0]?.[1],fmt(drives[0]?.[3],"GiB free"),purple))+
 '<div class="duo">'+graph("gpu_utilization",recent.slice(-62),60)+graph("cpu_utilization",recent.slice(-62),60,blue)+'</div>'+net+
 table("Cooling",["Hardware","Sensor","Current","Peak"],a.filter(r=>/Fans|Controls/i.test(r[1])).map(r=>[r[0],r[2],r[3],r[5]]));break;
 case 1:
 html=grid(gpu,memory,power,heat)+list(d.nvidia).map(x=>table(x.name,["NVIDIA-SMI field","Reading"],Object.entries(x))).join("")+
 sensors(a.filter(r=>/nvidia|geforce/i.test(r[0])))+gp()+list(d.driver).map(x=>table(x.name+" · driver details",["Field","Reading"],x.fields)).join("");break;
 case 2:html=sensors(a.filter(r=>/intel.*graphics|uhd graphics/i.test(r[0])));break;
 case 3:html=grid(cpu,thermal,card("Physical cores",s.physical_cores),card("Logical processors",s.logical_processors))+
 panel("Logical processor load",'<div class="threads">'+list(s.cpu_per_thread).map((v,i)=>'<div style="background:rgba(99,230,194,'+(.05+v*.006)+')">T'+i+'<br>'+fmt(v,"%")+'</div>').join("")+"</div>")+
 sensors(a.filter(r=>/core i|intel.*cpu|ryzen|processor/i.test(r[0])));break;
 case 4:html=grid(ram,card("Available",fmt(s.ram_available_gb,"GiB")),card("Total",fmt(s.ram_total_gb,"GiB")),card("Swap",fmt(s.swap_percent,"%"),s.swap_percent))+sensors(a.filter(r=>/memory|dimm|g skill|ram\b/i.test(r[0]+" "+r[7])));break;
 case 5:html=grid(heat,thermal,card("GPU fan",fmt(m.gpu_fan,"%"),m.gpu_fan))+sensors(a.filter(r=>/temp|fan|pump|controls|°|rpm/i.test(r.slice(1,4).join(" "))));break;
 case 6:html=grid(card("Read",speed(s.read)),card("Write",speed(s.write)))+table("Volumes",["Volume","Used %","Used GiB","Free GiB"],drives)+table("Disk counters",["Counter","Value"],Object.entries(s.disk_io||{}))+sensors(a.filter(r=>/ssd|nvme|disk|hdd|storage|ata\//i.test(r[0]+" "+r[7])));break;
 case 7:html=grid(card("Download",speed(s.down)),card("Upload",speed(s.up)))+table("Interfaces",["Adapter","State","RX B/s","TX B/s","RX bytes","TX bytes","RX packets","TX packets","RX errors","TX errors","RX drops","TX drops"],list(s.interfaces))+sensors(a.filter(r=>/nic\/|ethernet|wi-fi|tailscale|network/i.test(r[0]+" "+r[7])));break;
 case 8:html=gp()+table("Running processes",["PID","Process","CPU %","RSS MiB"],procs,2,-1);break;
 case 9:html=grid(card("Ollama",o.online?"Online":"Offline"),card("Loaded models",o.online?o.models.length:null))+
 table("Model residency",["Model","Size GiB","GPU GiB","Other GiB (est.)","Context","Expires"],list(o.models).map(x=>[x.name,fmt(num(x.size)?x.size/2**30:NaN),fmt(num(x.size_vram)?x.size_vram/2**30:NaN),fmt(num(x.size_vram)&&num(x.size)?(x.size-x.size_vram)/2**30:NaN),x.context_length,x.expires_at]),0)+
 "<p>Only instrumented requests report generation speed and first visible output. See the README for setup.</p>"+table("Recorded requests",["UTC","Model","Input tokens","Output tokens","tok/s","First ms","Load ms","Total ms"],list(d.inference),0,-1);break;
 case 10:html=table("Sources",["Service","Last result"],[["FastAPI",d.timestamp?"Sample received":"Waiting"],["Ollama",o.online?"Online":"Unavailable"],["LibreHardwareMonitor",d.hardware_sensors?.Children?"Responding":"Unavailable"],["NVIDIA",g.name],["Port 3000 · assumed Open WebUI",typeof d.webui==="string"?d.webui:null],["Tailscale",typeof d.tailscale==="string"?d.tailscale:null],["Last extended check",d.checked],["Last sample",d.timestamp],["Collection time",fmt(d.collection_time_ms,"ms")],["Uptime",fmt(s.uptime_seconds/3600,"hours")]])+(errors.length?table("Errors",["Source","Message"],errors):"");break;
 case 11:html=graph($("metric").value,selected(),+$("range").value)+
 "<footer>"+selected().length+" samples · "+(+$("range").value>3600?"SQLite, one reading per "+(+$("range").value>604800?"5 min":+$("range").value>86400?"2 min":"10 s"):"Live buffer, approximately every second")+" · Exports include all summary metrics in original units.</footer>";break;
 case 12:html=sensors(a);break;
 }
 const scroll=[...document.querySelectorAll(".scroll")].map(x=>[x.scrollLeft,x.scrollTop]);
 $("view").innerHTML=html;
 document.querySelectorAll(".scroll").forEach((x,i)=>{if(scroll[i])x.scrollTo(...scroll[i])});
 redraw();
}
function redraw(){document.querySelectorAll("canvas").forEach((c,i)=>draw(c,plots[i]))}
window.onresize=redraw;
function selected(){
 const seconds=+$("range").value;
 return seconds>3600?archive:recent.filter(x=>Date.parse(x.timestamp)>=Date.parse(data.timestamp)-seconds*1000);
}
async function historyLoad(){
 if(paused)return;
 const seconds=+$("range").value,stored=seconds>3600;
 if(stored&&archive.window!==seconds)archive=[];
 try{
  const r=await fetch("/api/history?seconds="+(stored?seconds:3600)+"&stored="+stored);
  if(!r.ok)throw Error();
  const a=await r.json();
  if(paused||seconds!==+$("range").value)return;
  if(stored){archive=a;archive.window=seconds;}
  else recent=[...a,...recent.filter(x=>!a.length||x.timestamp>a.at(-1).timestamp)].slice(-3600);
  render();
 }catch{$("notice").textContent="History unavailable"}
}
$("metric").innerHTML=Object.entries(metrics).map(([k,v])=>'<option value="'+k+'">'+v[0]+"</option>").join("");
for(const [k,v] of Object.entries({speed:1,unit:"C",hot:83,warm:95,high:95,metric:"gpu_utilization",range:60})){
 $(k).value=localStorage.getItem("ham."+k)||v;
 $(k).onchange=()=>{if(!$(k).value||!$(k).checkValidity())$(k).value=v;localStorage.setItem("ham."+k,$(k).value);if(k==="range")historyLoad();render()};
}
function go(i){
 page=i;
 $("filter").value="";
 $("searchbar").hidden=i===11;
 $("rangebar").hidden=i!==11;
 document.querySelector("h1").textContent=pages[i];
 [...nav.children].forEach((b,j)=>b.classList.toggle("on",i===j));
 window.scrollTo(0,0);
 if(i===11)historyLoad();
 render();
}
pages.forEach((name,i)=>{
 const b=document.createElement("button");
 b.innerHTML="<span>"+String(i+1).padStart(2,"0")+"</span>"+name;
 b.onclick=()=>go(i);nav.append(b);
});
$("filter").oninput=render;
$("settings").onclick=()=>document.querySelector("dialog").showModal();
$("full").onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
if(!document.fullscreenEnabled)$("full").hidden=true;
$("pause").onclick=()=>{paused=!paused;$("pause").textContent=paused?"Resume":"Pause";if(!paused){historyLoad();stamp=0}statusUpdate()};
for(const type of ["csv","json"])$(type).onclick=()=>{
 const rows=selected();if(!rows.length)return;
 const text=type==="json"?JSON.stringify(rows):[Object.keys(rows[0]),...rows.map(x=>Object.values(x))].map(r=>r.join(",")).join("\r\n");
 const a=document.createElement("a");
 a.href=URL.createObjectURL(new Blob([text],{type:type==="json"?"application/json":"text/csv"}));a.download="hamgpt-history."+type;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
function statusUpdate(){
 const x=paused?"Paused":!connected?"Reconnecting…":!received||Date.now()-received>5000?"Stale":"Live";
 $("status").textContent="● "+x;$("status").className=x==="Live"?"":"warn";
}
let lastTime;
function connect(){
 const ws=new WebSocket((location.protocol==="https:"?"wss://":"ws://")+location.host+"/ws");
 ws.onopen=()=>{connected=true;historyLoad()};
 ws.onmessage=e=>{
  const x=JSON.parse(e.data);
  if(paused)return;
  if(x.timestamp&&x.timestamp!==lastTime){
   received=Date.now();lastTime=x.timestamp;
   if(x.metrics){recent.push(x.metrics);if(recent.length>3600)recent.shift()}
  }
  if(Date.now()-stamp>=+$("speed").value*1000-80||x.error){
   data=x;stamp=Date.now();render();
  }
  statusUpdate();
 };
 ws.onclose=()=>{connected=false;statusUpdate();setTimeout(connect,2000)};
 ws.onerror=()=>ws.close();
}
setInterval(statusUpdate,1000);
setInterval(()=>{if(page===11&&+$("range").value>3600)historyLoad()},30000);
go(0);connect();
