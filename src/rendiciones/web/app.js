"use strict";
const P=new URLSearchParams(location.search);
let API=null;
const LINKS={github:"https://github.com/AndresBaldeonMora",linkedin:"https://www.linkedin.com/in/andresbaldeonmora/",cv:""};
const QUALITY={tests:53};
const T={es:{nav:["Mesa de ejecución","Excepciones","Reglas","Historial","Cómo está hecho","Caso de estudio"],fict:"Datos inventados: empleados y empresas ficticios. Proyecto propio en Python; no es UiPath ni SAP Build.",demo:"Modo demostración: el flujo se simula en este navegador.",theme:["Modo oscuro","Modo claro"],
h:"Sube las rendiciones. El flujo revisa cada una",lead:"Aprueba lo claro y te deja solo lo que necesita una persona.",drop:"Suelta aquí un Excel o CSV. Columnas: id, empleado, fecha, categoria, monto, comprobante, autorizacion. Máximo 2 000 filas.",choose:"Elegir archivo",load:"Cargar 40 rendiciones de ejemplo",run:"Ejecutar",pause:"Pausar",step:"Paso a paso",reset:"Reiniciar",
states:{empty:"Sin archivo",loading:"Leyendo archivo…",ready:"Listo para ejecutar",running:"Ejecutando",paused:"Pausada",done:"Terminada"},steps:["Leer archivo","Limpiar datos","Validar campos","Reglas de política","Decidir","Registrar","Exportar"],c:["procesadas","pasan","se desvían","rechazadas"],log:"Registro en vivo",res:"Resultados",logEmpty:"El registro aparece al ejecutar.",f:["Todas","Aprobadas","Derivadas","Rechazadas"],cols:["ID","Empleado","Fecha","Categoría","Monto","Comprobante","Estado"],st:{approved:"✓ Aprobada",diverted:"↳ Derivada",rejected:"✕ Rechazada",pending:"· Pendiente"},
sum:(a,b,c,d,e)=>`${a} rendiciones · ${b} aprobadas · ${c} derivadas · ${d} rechazadas · ${e} aprobados`,xlsx:"Descargar resultados",csvlog:"Descargar log CSV",clean:"Terminada sin excepciones. Nada espera una decisión.",withx:n=>`${n} rendiciones esperan una decisión.`,goq:"Abrir la cola",
errCols:"Faltan columnas",errColsT:c=>`El archivo no tiene: ${c}. Corrige los encabezados y súbelo de nuevo.`,big:"Archivo demasiado grande",bigT:n=>`Tiene ${n} filas. El máximo es 2 000.`,errApi:"La API no respondió",errApiT:"No se pudo completar la operación. El archivo no se procesó.",retry:"Reintentar",type:"Formato no admitido",typeT:"En modo demostración solo se lee CSV. El Excel lo procesa la API.",typeApi:"Solo se admiten archivos .csv y .xlsx.",badFile:"Archivo no válido",
qh:"Cola de excepciones",qlead:"Cada caso muestra la regla que lo desvió. La decisión queda anotada con autor y hora.",qempty:"Cola vacía",qemptyT:"No queda ninguna rendición por decidir.",qnone:"Todavía no hay ejecución",approve:"Aprobar",reject:"Rechazar",ask:"Pedir información",note:"Nota (obligatoria al rechazar)",needNote:"Escribe el motivo antes de rechazar.",asked:"Información pedida",who:"revisor.demo",
rh:"Reglamento",rlead:"Los umbrales son datos: cámbialos, vuelve a ejecutar y cambia el resultado.",pass:"Pasa",fail:"Falla",eff:{reject:"Si falla: se rechaza",divert:"Si falla: se deriva"},saved:"Umbral guardado. Reinicia y ejecuta para aplicarlo.",lab:{dias:"Plazo (días)",alimentacion:"Alimentación (S/ por día)",transporte:"Transporte (S/)",hospedaje:"Hospedaje (S/ por noche)",monto:"Desde (S/)"},
hh:"Ejecuciones de esta sesión",hcols:["Hora","Archivo","Total","Aprobadas","Derivadas","Rechazadas"],hempty:"Ninguna todavía",hemptyT:"Ejecuta un archivo para verlo aquí.",
author:"Miguel Andrés Baldeón Mora · Junior Developer (Data & Automation) · Perú · disponible para trabajo remoto",file:"rendiciones_ejemplo.csv",human:"decisión humana"},
en:{nav:["Run desk","Exceptions","Rules","History","How it is built","Case study"],fict:"Invented data: fictional employees and companies. A personal Python project; it is not UiPath or SAP Build.",demo:"Demo mode: the flow is simulated in this browser.",theme:["Dark mode","Light mode"],
h:"Upload the expense claims. The flow checks each one",lead:"It approves the clear ones and leaves you only what needs a person.",drop:"Drop an Excel or CSV here. Columns: id, empleado, fecha, categoria, monto, comprobante, autorizacion. 2,000 rows max.",choose:"Choose file",load:"Load 40 sample claims",run:"Run",pause:"Pause",step:"Step",reset:"Reset",
states:{empty:"No file",loading:"Reading file…",ready:"Ready to run",running:"Running",paused:"Paused",done:"Finished"},steps:["Read file","Clean data","Validate fields","Policy rules","Decide","Record","Export"],c:["processed","pass","diverted","rejected"],log:"Live log",res:"Results",logEmpty:"The log appears when you run.",f:["All","Approved","Diverted","Rejected"],cols:["ID","Employee","Date","Category","Amount","Receipt","Status"],st:{approved:"✓ Approved",diverted:"↳ Diverted",rejected:"✕ Rejected",pending:"· Pending"},
sum:(a,b,c,d,e)=>`${a} claims · ${b} approved · ${c} diverted · ${d} rejected · ${e} approved`,xlsx:"Download results",csvlog:"Download log CSV",clean:"Finished with no exceptions. Nothing is waiting.",withx:n=>`${n} claims are waiting for a decision.`,goq:"Open the queue",
errCols:"Missing columns",errColsT:c=>`The file lacks: ${c}. Fix the headers and upload again.`,big:"File too large",bigT:n=>`It has ${n} rows. The limit is 2,000.`,errApi:"The API did not respond",errApiT:"The operation did not finish. The file was not processed.",retry:"Retry",type:"Unsupported format",typeT:"Demo mode reads CSV only. Excel is processed by the API.",typeApi:"Only .csv and .xlsx files are accepted.",badFile:"Invalid file",
qh:"Exception queue",qlead:"Each case shows the rule that diverted it. The decision is logged with author and time.",qempty:"Queue empty",qemptyT:"No claims left to decide.",qnone:"No run yet",approve:"Approve",reject:"Reject",ask:"Ask for information",note:"Note (required to reject)",needNote:"Write the reason before rejecting.",asked:"Information requested",who:"revisor.demo",
rh:"Policy rulebook",rlead:"Thresholds are data: change them, run again and the result changes.",pass:"Passes",fail:"Fails",eff:{reject:"On failure: rejected",divert:"On failure: diverted"},saved:"Threshold saved. Reset and run to apply it.",lab:{dias:"Limit (days)",alimentacion:"Meals (S/ per day)",transporte:"Transport (S/)",hospedaje:"Lodging (S/ per night)",monto:"Above (S/)"},
hh:"Runs in this session",hcols:["Time","File","Total","Approved","Diverted","Rejected"],hempty:"None yet",hemptyT:"Run a file to see it here.",
author:"Miguel Andrés Baldeón Mora · Junior Developer (Data & Automation) · Peru · available for remote work",file:"rendiciones_ejemplo.csv",human:"human decision"}};
const IDS=["read","clean","validate","rules","decide","log","export"],COLS=["id","empleado","fecha","categoria","monto","comprobante","autorizacion"];
const S={lang:P.get("lang")||"es",theme:P.get("theme")||"light",state:"empty",rows:[],file:"",runId:null,results:new Map(),events:[],cursor:0,queue:[],filter:"all",error:null,history:[],thr:{},saved:false,noteErr:null,notes:{}};
const MAP={pass:"approved",divert:"diverted",reject:"rejected"};
const root=document.getElementById("root"),L=()=>T[S.lang];
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const money=v=>"S/ "+Number(v||0).toFixed(2).replace(".",",").replace(/\B(?=(\d{3})+,)/g," ");
const val=(code,k)=>S.thr[code]?.[k]??RULES.find(r=>r.code===code).values[k];
const now=()=>new Date().toLocaleTimeString("es-PE",{hour12:false});

/* ---- simulación local de las reglas ---- */
function evaluate(rows){
 const seen=new Set(),out=new Map(),es=S.lang==="es";
 for(const r of rows){const why=[];const add=(code,e,n)=>why.push({code,message:es?e:n,effect:RULES.find(x=>x.code===code).effect});
  const empty=["employee","date","category","amount","doc"].filter(k=>r[k]===""||r[k]==null||Number.isNaN(r[k]));
  if(empty.length)add("CAMPOS","Falta un campo obligatorio","A required field is empty");
  const days=(new Date(HOY)-new Date(r.date))/864e5;
  if(r.date&&(days<0||days>val("FECHA","dias")))add("FECHA",days<0?"La fecha es futura":`Fecha de hace ${days} días; el plazo es ${val("FECHA","dias")}`,days<0?"Date is in the future":`Dated ${days} days ago; the limit is ${val("FECHA","dias")}`);
  const known=["alimentacion","transporte","hospedaje"].includes(r.category);
  if(r.category&&!known)add("CATEG",`Categoría no reconocida: ${r.category}`,`Unknown category: ${r.category}`);
  if(r.doc&&!/^[FBE]\d{3}-\d{1,8}$/.test(r.doc))add("COMPROBANTE",`Comprobante con formato no válido: ${r.doc}`,`Invalid receipt format: ${r.doc}`);
  if(r.doc&&seen.has(r.doc))add("DUP",`El comprobante ${r.doc} ya fue rendido`,`Receipt ${r.doc} was already claimed`);seen.add(r.doc);
  if(known&&r.amount>val("TOPE",r.category))add("TOPE",`Monto de ${money(r.amount)} supera el tope de ${r.category}: ${money(val("TOPE",r.category))}`,`${money(r.amount)} exceeds the ${r.category} cap of ${money(val("TOPE",r.category))}`);
  if(r.amount>val("AUTORIZ","monto")&&!r.auth)add("AUTORIZ",`Monto de ${money(r.amount)} supera ${money(val("AUTORIZ","monto"))} sin autorización`,`${money(r.amount)} exceeds ${money(val("AUTORIZ","monto"))} without authorisation`);
  out.set(r.id,{...r,reasons:why,status:why.some(w=>w.effect==="reject")?"rejected":why.length?"diverted":"approved"})}
 return out}
function plan(){ // un evento por registro y estación
 const ev=[],all=evaluate(S.rows);S.final=all;
 IDS.forEach(step=>{for(const x of all.values()){const here=x.reasons.filter(w=>RULES.find(r=>r.code===w.code).step===step);
  const gone=x.reasons.some(w=>w.effect==="reject"&&step==="rules"&&IDS.indexOf(RULES.find(r=>r.code===w.code).step)<IDS.indexOf(step));if(gone)continue;
  let o=here.some(w=>w.effect==="reject")?"reject":here.length?"divert":"pass";if(step==="decide")o={approved:"pass",diverted:"divert",rejected:"reject"}[x.status];
  ev.push({step,record_id:x.id,outcome:o,reason:(here[0]||(step==="decide"&&x.reasons[0])||{}).message||""})}});
 return ev}
function apply(e){
 e.ts=e.ts||now();S.events.push(e);
 if(API){S.cursor++;if(e.step==="decide"){const b=S.byId.get(e.record_id);if(b)S.results.set(e.record_id,{...b,status:MAP[e.outcome],reasons:[]})}}
 if(e.step==="decide"&&S.final){const f=S.final.get(e.record_id);S.results.set(e.record_id,f);if(f.status==="diverted")S.queue.push(f.id)}}
let timer=null;
function finish(){clearInterval(timer);S.state="done";S.history.unshift({time:now(),file:S.file,...counts()});render()}
function tick(n){const ev=S.plan.slice(S.cursor,S.cursor+n);ev.forEach(apply);S.cursor+=ev.length;if(S.cursor>=S.plan.length)finish();else render()}
function start(){if(API)return startApi(false);if(!S.plan||!S.cursor){S.plan=plan()}S.state="running";clearInterval(timer);timer=setInterval(()=>tick(4),90);render()}
function stepOnce(){if(API)return startApi(true);if(!S.cursor)S.plan=plan();clearInterval(timer);S.state="paused";const st=S.plan[S.cursor]?.step;tick(S.plan.filter((e,i)=>i>=S.cursor&&e.step===st).length)}
let pend=null;
function reset(keep=true){clearInterval(timer);es?.close();Object.assign(S,{events:[],cursor:0,plan:null,queue:[],results:new Map(),error:null,noteErr:null,state:keep&&S.rows.length?"ready":"empty"});if(!keep){S.rows=[];S.file=""}
 if(API&&S.runId&&keep)pend=call(`/api/runs/${S.runId}/reset`,{method:"POST"}).catch(()=>{S.error=[L().errApi,L().errApiT];render()});render()}
function counts(){const v=[...S.results.values()];return{total:S.rows.length,approved:v.filter(x=>x.status==="approved").length,diverted:v.filter(x=>x.status==="diverted").length,rejected:v.filter(x=>x.status==="rejected").length,approved_amount:v.filter(x=>x.status==="approved").reduce((a,x)=>a+x.amount,0)}}

/* ---- API real ---- */
let es=null,last=null;
async function call(url,opt){const r=await fetch(API+url,opt);if(!r.ok){const b=await r.json().catch(()=>({}));throw Object.assign(new Error(b.message||r.status),b)}return r.json()}
async function upload(file){S.state="loading";S.error=null;render();last=()=>upload(file);
 try{if(API){let r;if(file){const f=new FormData();f.append("file",file);r=await call("/api/runs?lang="+S.lang,{method:"POST",body:f})}else r=await call("/api/samples?lang="+S.lang);
   clearInterval(timer);es?.close();Object.assign(S,{events:[],cursor:0,plan:null,queue:[],results:new Map(),noteErr:null,notes:{}});
   S.runId=r.run_id;S.file=r.file||(file?file.name:L().file);S.rows=r.records;S.byId=new Map(r.records.map(x=>[x.id,x]));S.state="ready";return render()}
  if(!file){S.rows=SAMPLE.map(x=>({...x}));S.file=L().file;S.runId="demo";return reset()}
  if(!/\.csv$/i.test(file.name)){S.error=[L().type,L().typeT];S.state="empty";return render()}
  parse(await file.text(),file.name)
 }catch(e){console.warn(e);S.error=apiError(e);S.state="empty";render()}}
function apiError(e){const l=L();if(e.code==="missing_columns")return[l.errCols,l.errColsT(e.missing.join(", "))];if(e.code==="too_many_rows")return[l.big,l.bigT(e.rows)];if(e.code==="bad_type")return[l.type,l.typeApi];if(["empty_file","bad_file","too_large"].includes(e.code))return[l.badFile,e.message];return[l.errApi,l.errApiT,true]}
function parse(text,name){const lines=text.trim().split(/\r?\n/),sep=lines[0].includes(";")?";":",",head=lines[0].toLowerCase().split(sep).map(h=>h.trim());
 const miss=COLS.slice(0,6).filter(c=>!head.includes(c));
 if(miss.length){S.error=[L().errCols,L().errColsT(miss.join(", "))];S.state="empty";return render()}
 if(lines.length-1>2000){S.error=[L().big,L().bigT(lines.length-1)];S.state="empty";return render()}
 S.rows=lines.slice(1).map(l=>{const c=l.split(sep),g=k=>(c[head.indexOf(k)]||"").trim();return{id:g("id"),employee:g("empleado"),date:g("fecha"),category:g("categoria"),amount:g("monto")===""?"":Number(g("monto").replace(",",".")),doc:g("comprobante"),auth:g("autorizacion")}});
 S.file=name;reset()}
let queued=false;
function paint(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;render()})}
async function startApi(single){await pend;S.state="running";es?.close();
 es=new EventSource(`${API}/api/runs/${S.runId}/events?lang=${S.lang}&start=${S.cursor}${single?"&step=1":""}`);
 es.onmessage=async m=>{const d=JSON.parse(m.data);
  if(d.paused){es.close();S.state="paused";return paint()}
  if(d.done){es.close();const r=await call(`/api/runs/${S.runId}?lang=${S.lang}`);S.results=new Map(r.records.map(x=>[x.id,x]));S.rows=r.records;S.byId=new Map(r.records.map(x=>[x.id,x]));S.queue=r.records.filter(x=>x.status==="diverted").map(x=>x.id);return finish()}
  apply(d);paint()};
 es.onerror=()=>{es.close();S.error=[L().errApi,L().errApiT,true];S.state="ready";render()};render()}
async function decide(id,action){const note=(S.notes[id]||"").trim();if(action==="reject"&&!note){S.noteErr=id;return render()}
 if(API){try{await call(`/api/runs/${S.runId}/records/${encodeURIComponent(id)}/decision?lang=${S.lang}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action,note})})}catch(e){S.error=[L().errApi,L().errApiT];return render()}}
 const r=S.results.get(id);if(action==="ask")r.asked=true;else{r.status=action==="approve"?"approved":"rejected";S.queue=S.queue.filter(x=>x!==id)}
 S.events.push({step:"decide",record_id:id,outcome:action,reason:`${L().human} · ${L().who}${note?" · "+note:""}`,ts:now()});S.noteErr=null;render()}
async function relang(){if(API&&S.runId&&S.state==="done"){try{const r=await call(`/api/runs/${S.runId}?lang=${S.lang}`);S.results=new Map(r.records.map(x=>[x.id,x]));S.rows=r.records;S.byId=new Map(r.records.map(x=>[x.id,x]))}catch(e){console.warn(e)}}render()}
function download(kind){if(API){location.href=`${API}/api/runs/${S.runId}/${kind==="log"?"log.csv":"export.xlsx?lang="+S.lang}`;return}
 const q=a=>a.map(v=>`"${String(v??"").replace(/"/g,'""').replace(/^[=+\-@]/,"'$&")}"`).join(",");
 const lines=kind==="log"?[q(["ts","step","record_id","outcome","reason"]),...S.events.map(e=>q([e.ts,e.step,e.record_id,e.outcome,e.reason]))]:[q([...COLS,"estado","motivos"]),...[...S.results.values()].map(x=>q([x.id,x.employee,x.date,x.category,x.amount,x.doc,x.auth,x.status,x.reasons.map(w=>w.code).join(" ")]))];
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["﻿"+lines.join("\n")],{type:"text/csv"}));a.download=kind==="log"?"log.csv":"resultados.csv";a.click()}

/* ---- vistas ---- */
const msg=(t,b,extra="",bad)=>`<div class="msg${bad?" bad":""}" role="${bad?"alert":"status"}"><strong>${t}</strong>${b}${extra}</div>`;
function line(){const l=L(),cur=S.events.filter(e=>IDS.includes(e.step)).at(-1);
 return `<ol class="line" aria-label="${l.steps.join(", ")}">${IDS.map((id,i)=>{const ev=S.events.filter(e=>e.step===id&&!String(e.reason).includes(l.human)),n=o=>ev.filter(e=>e.outcome===o).length;
  const total=S.plan?S.plan.filter(e=>e.step===id).length:S.rows.length,act=S.state!=="done"&&cur?.step===id,done=S.state==="done"||(cur&&IDS.indexOf(cur.step)>i)||(ev.length&&ev.length>=total);
  return `<li class="st${act?" act":done?" done":""}"${act?' aria-current="step"':""}><span class="dot">${i+1}</span><div class="stname">${l.steps[i]}</div><ul class="cnt"><li><b>${ev.length}</b>${l.c[0]}</li><li><b>${n("pass")}</b>${l.c[1]}</li><li class="d"><b>${n("divert")}</b>${l.c[2]}</li><li class="x"><b>${n("reject")}</b>${l.c[3]}</li></ul><span class="here">${act?"▲ "+cur.record_id:""}</span></li>`}).join("")}</ol>`}
function table(){const l=L(),all=S.rows.map(r=>S.results.get(r.id)||{...r,status:"pending"}),list=all.filter(r=>S.filter==="all"||r.status===S.filter);
 return `<div class="seg">${["all","approved","diverted","rejected"].map((k,i)=>`<button data-filter="${k}" aria-pressed="${S.filter===k}">${l.f[i]}</button>`).join("")}</div>
 <div class="scroll res" tabindex="0"><table><thead><tr>${l.cols.map((c,i)=>`<th scope="col"${i===4?' class="num"':""}>${c}</th>`).join("")}</tr></thead><tbody>${list.map(r=>`<tr><td class="mono">${esc(r.id)}</td><td>${esc(r.employee)||"—"}</td><td class="mono">${esc(r.date)}</td><td>${esc(r.category)}</td><td class="num">${money(r.amount)}</td><td class="mono">${esc(r.doc)}</td><td><span class="tag ${r.status}" title="${esc((r.reasons||[]).map(w=>w.code).join(" "))}">${l.st[r.status]}</span></td></tr>`).join("")}</tbody></table></div>`}
function vDesk(){const l=L(),s=S.state,c=counts(),busy=s==="running";
 return `<h1>${l.h}</h1><p class="lead">${l.lead}</p>
 <div class="feed" data-drop><p>${S.file?`<b class="mono">${esc(S.file)}</b> · ${S.rows.length}`:l.drop}</p><label class="btn">${l.choose}<input type="file" accept=".csv,.xlsx" data-file style="position:absolute;opacity:0;width:1px"></label><button class="lk" data-act="sample">${l.load}</button></div>
 ${S.error?msg(S.error[0],S.error[1],S.error[2]?`<p><button class="btn" data-act="retry">${l.retry}</button></p>`:"",true):""}
 <div class="bar"><button class="btn go" data-act="run" ${["ready","paused"].includes(s)?"":"disabled"}>${l.run}</button><button class="btn" data-act="pause" ${busy?"":"disabled"}>${l.pause}</button><button class="btn" data-act="step" ${["ready","paused"].includes(s)?"":"disabled"}>${l.step}</button><button class="btn" data-act="reset" ${S.rows.length?"":"disabled"}>${l.reset}</button><span class="state" role="status">${l.states[s]}</span></div>
 ${line()}
 ${s==="done"?(S.queue.length?msg(l.withx(S.queue.length),"",`<a href="#/excepciones">${l.goq}</a>`):msg(l.clean,"")):""}
 <div class="split"><section><h2>${l.log}</h2><ol class="log mono" tabindex="0" aria-label="${l.log}">${S.events.length?S.events.slice(-60).reverse().map(e=>`<li>${esc(e.ts).slice(-8)} ${esc(e.step).padEnd(8)} ${esc(e.record_id)} ${esc(e.outcome)}${e.reason?" · "+esc(e.reason):""}</li>`).join(""):`<li>${l.logEmpty}</li>`}</ol>${s==="done"?`<p><button class="lk" data-act="log">${l.csvlog}</button></p>`:""}</section>
 <section><h2>${l.res}</h2>${S.rows.length?table():msg(l.states.empty,l.drop)}${s==="done"?`<p><button class="lk" data-act="xlsx">${l.xlsx}${API?" (.xlsx)":" (.csv)"}</button></p>`:""}</section></div>
 <p class="sum">${l.sum(c.total,c.approved,c.diverted,c.rejected,money(c.approved_amount))}</p>`}
function vQueue(){const l=L();
 return `<h1>${l.qh} (${S.queue.length})</h1><p class="lead">${l.qlead}</p>${S.error?msg(S.error[0],S.error[1],"",true):""}
 ${!S.queue.length?msg(S.results.size?l.qempty:l.qnone,S.results.size?l.qemptyT:l.hemptyT):S.queue.map(id=>{const r=S.results.get(id);return `<article class="exc"><div class="id">${esc(id)}</div><div>${r.reasons.map(w=>`<p class="why"><span class="code">${w.code}</span> · ${esc(w.message)}</p>`).join("")}<dl><dt>${l.cols[1]}</dt><dd>${esc(r.employee)}</dd><dt>${l.cols[2]}</dt><dd class="mono">${esc(r.date)}</dd><dt>${l.cols[3]}</dt><dd>${esc(r.category)}</dd><dt>${l.cols[4]}</dt><dd>${money(r.amount)}</dd><dt>${l.cols[5]}</dt><dd class="mono">${esc(r.doc)}</dd></dl>${r.asked?`<p class="tag diverted">${l.asked}</p>`:""}</div>
 <div><label>${l.note}<textarea rows="2" data-note="${esc(id)}">${esc(S.notes[id])}</textarea></label>${S.noteErr===id?`<p class="tag rejected" role="alert">${l.needNote}</p>`:""}<div class="bar"><button class="btn go" data-dec="approve" data-id="${esc(id)}">${l.approve}</button><button class="btn no" data-dec="reject" data-id="${esc(id)}">${l.reject}</button><button class="lk" data-dec="ask" data-id="${esc(id)}">${l.ask}</button></div></div></article>`}).join("")}`}
function vRules(){const l=L(),lg=S.lang;
 return `<h1>${l.rh}</h1><p class="lead">${l.rlead}</p>${S.saved?msg(l.saved,""):""}${RULES.map((r,i)=>`<section class="rule"><div><div class="code">${i+1}. ${r.code}</div><span class="tag ${r.effect==="reject"?"rejected":"diverted"}">${l.eff[r.effect]}</span></div><div><b>${r.name[lg]}</b><br>${r.check[lg]}${r.values?`<div class="bar">${Object.keys(r.values).map(k=>`<label>${l.lab[k]}<br><input type="number" min="0" data-rule="${r.code}" data-key="${k}" value="${val(r.code,k)}"></label>`).join("")}</div>`:""}</div><dl><dt>${l.pass}</dt><dd class="mono">${r.ok}</dd><dt>${l.fail}</dt><dd class="mono">${r.bad[lg]}</dd></dl></section>`).join("")}`}
function vHist(){const l=L();return `<h1>${l.hh}</h1>${S.history.length?`<div class="scroll"><table><thead><tr>${l.hcols.map(c=>`<th>${c}</th>`).join("")}</tr></thead><tbody>${S.history.map(h=>`<tr><td class="mono">${h.time}</td><td class="mono">${esc(h.file)}</td><td>${h.total}</td><td>${h.approved}</td><td>${h.diverted}</td><td>${h.rejected}</td></tr>`).join("")}</tbody></table></div><p><button class="lk" data-act="log">${l.csvlog}</button></p>`:msg(l.hempty,l.hemptyT)}`}
const links=()=>{const a=[["github","GitHub"],["linkedin","LinkedIn"],["cv","CV"]].filter(([k])=>LINKS[k]);return a.length?`<p>${a.map(([k,n])=>`<a href="${esc(LINKS[k])}" rel="noopener">${n}</a>`).join(" · ")}</p>`:""};
const flow=()=>`<ol class="line" aria-label="${L().steps.join(", ")}">${L().steps.map((n,i)=>`<li class="st done"><span class="dot">${i+1}</span><div class="stname">${n}</div></li>`).join("")}</ol>`;
const equiv=()=>{const es=S.lang==="es";return `<div class="scroll"><table><thead><tr><th>${es?"Este proyecto":"This project"}</th><th>UiPath</th><th>SAP Build Process Automation</th></tr></thead><tbody>${(es?[["Paso","Actividad","Paso / actividad"],["Flujo","Workflow","Proceso"],["Regla","Regla de negocio","Decisión"],["Cola de excepciones","Cola de Orchestrator / Action Center","Formulario de aprobación"],["Registro","Log","Registro de procesos"]]:[["Step","Activity","Step / activity"],["Flow","Workflow","Process"],["Rule","Business rule","Decision"],["Exception queue","Orchestrator queue / Action Center","Approval form"],["Log","Log","Process log"]]).map(r=>`<tr>${r.map(c=>`<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`};
function vHow(){const es=S.lang==="es";return `<h1>${es?"Un flujo de siete pasos, escrito en Python":"A seven-step flow written in Python"}</h1><p class="lead">${es?"No es UiPath ni SAP Build. Reproduce el mismo tipo de flujo para verlo y probarlo sin licencias.":"It is not UiPath or SAP Build. It reproduces the same kind of flow so it can be seen and tried without licences."}</p>
 <p class="mono">Excel/CSV → FastAPI → ${es?"limpieza y validación":"cleaning, validation"} → ${es?"reglas":"rules"} → SQLite → SSE → ${es?"navegador":"browser"} → openpyxl</p>
 ${flow()}<h2>${es?"Equivalencias con RPA":"RPA equivalents"}</h2>${equiv()}<h2>Stack</h2><p>Python, FastAPI, openpyxl, SQLite, Docker, GitHub Actions</p><p class="mono">${QUALITY.tests} ${es?"pruebas":"tests"} · CI · Docker</p><h2>${es?"Autor":"Author"}</h2><p>${L().author}</p>${links()}`}
function vCase(){const es=S.lang==="es";const P2=es?[["El problema","Revisar rendiciones a mano es repetir las mismas preguntas fila por fila: si está completo, si la fecha entra en plazo, si el monto respeta el tope, si ese comprobante ya se pagó. Lo que de verdad pide criterio se pierde entre lo evidente."],["Qué hace","Recibe un Excel o CSV, pasa cada registro por siete pasos y lo deja aprobado, derivado o rechazado, con el motivo escrito."],["Cómo funciona","Cada paso es una función que recibe registros y emite eventos. El navegador los dibuja sobre la línea a medida que llegan, así se ve dónde se desvió cada caso."],["Reglas","Siete reglas con código. Los umbrales viven como datos: cambiar el tope de transporte no exige tocar el programa."],["Excepciones y registro","Lo dudoso espera a una persona. Rechazar exige una nota, y toda decisión queda en el log con autor y hora."],["Límites","No lee fotos ni PDF de comprobantes ni los verifica ante SUNAT. No autentica usuarios. No es UiPath ni SAP Build. Los datos son inventados y no mido ahorro de tiempo ni precisión."]]
 :[["The problem","Reviewing expense claims by hand means asking the same questions row by row: is it complete, is the date in time, is the amount within the cap, was this receipt already paid. What really needs judgement gets lost among the obvious."],["What it does","It takes an Excel or CSV file, runs every record through seven steps and leaves it approved, diverted or rejected, with the reason written down."],["How it works","Each step is a function that takes records and emits events. The browser draws them on the line as they arrive, so you see where each case left it."],["Rules","Seven coded rules. Thresholds live as data: changing the transport cap does not require touching the program."],["Exceptions and log","Doubtful cases wait for a person. Rejecting requires a note, and every decision is logged with author and time."],["Limits","It does not read receipt photos or PDFs or verify them with SUNAT. It has no user login. It is not UiPath or SAP Build. The data is invented and I measure no time savings or accuracy."]];
 return `<div class="prose"><h1>${es?"Un revisor de gastos que muestra su trabajo":"An expense checker that shows its work"}</h1>${P2.map(([h,p])=>`<h2>${h}</h2><p>${p}</p>`).join("")}<h2>${es?"Equivalencias":"Equivalents"}</h2>${equiv()}<h2>${es?"Enlaces":"Links"}</h2>${links()}</div>`}
const ROUTES=[["#/",vDesk],["#/excepciones",vQueue],["#/reglas",vRules],["#/historial",vHist],["#/hecho",vHow],["#/caso",vCase]];
function render(){const l=L(),i=Math.max(0,ROUTES.findIndex(r=>r[0]===(location.hash||"#/")));document.documentElement.lang=S.lang;
 const a=document.activeElement,key=a&&root.contains(a)?[...a.attributes].filter(x=>x.name.startsWith("data-")).map(x=>`[${x.name}="${CSS.escape(x.value)}"]`).join(""):"",tops=[...root.querySelectorAll(".log,.res")].map(e=>e.scrollTop);
 root.innerHTML=`<div class="rd" data-theme="${S.theme}"><header class="top"><a class="brand" href="#/">Rendiciones</a><nav class="nav">${l.nav.map((t,k)=>`<a href="${ROUTES[k][0]}"${k===i?' aria-current="page"':""}>${t}${k===1&&S.queue.length?` (${S.queue.length})`:""}</a>`).join("")}</nav><div class="tools"><button class="lk" data-act="lang">${S.lang==="es"?"<b>ES</b> / EN":"ES / <b>EN</b>"}</button><button class="lk" data-act="theme">${l.theme[S.theme==="light"?0:1]}</button></div></header>
 <p class="fict" style="margin:0">${l.fict}${API?"":" "+l.demo}</p><main class="page">${ROUTES[i][1]()}</main><footer class="foot">${l.author}</footer></div>`;
 root.querySelectorAll(".log,.res").forEach((e,k)=>e.scrollTop=tops[k]||0);if(key)root.querySelector(key)?.focus({preventScroll:true})}
root.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const d=b.dataset,a=d.act;
 if(a==="lang"){S.lang=S.lang==="es"?"en":"es";if(S.final&&!API){const m=evaluate(S.rows);for(const[id,r]of S.results)r.reasons=m.get(id).reasons}relang()}
 if(a==="theme"){S.theme=S.theme==="light"?"dark":"light";render()}
 if(a==="sample")upload(null);if(a==="retry")last?.();if(a==="run")start();if(a==="step")stepOnce();if(a==="reset")reset();
 if(a==="pause"){clearInterval(timer);es?.close();S.state="paused";render()}
 if(a==="xlsx")download("x");if(a==="log")download("log");
 if(d.filter){S.filter=d.filter;render()}if(d.dec)decide(d.id,d.dec)});
root.addEventListener("change",async e=>{const t=e.target,d=t.dataset;if(d.file!=null&&t.files[0])upload(t.files[0]);
 if(d.rule){const keys=Object.keys(RULES.find(r=>r.code===d.rule).values);(S.thr[d.rule]??={})[d.key]=Number(t.value);const full=Object.fromEntries(keys.map(k=>[k,val(d.rule,k)]));S.thr[d.rule]=full;S.saved=true;if(API)await call(`/api/rules/${d.rule}`,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({threshold:full})}).catch(()=>{S.saved=false;S.error=[L().errApi,L().errApiT]});render()}});
root.addEventListener("input",e=>{if(e.target.dataset.note)S.notes[e.target.dataset.note]=e.target.value});
root.addEventListener("dragover",e=>{const z=e.target.closest("[data-drop]");if(z){e.preventDefault();z.classList.add("over")}});
root.addEventListener("drop",e=>{if(e.target.closest("[data-drop]")){e.preventDefault();upload(e.dataTransfer.files[0])}});
addEventListener("hashchange",()=>{S.saved=false;render();scrollTo(0,0)});
async function boot(){
 if(P.get("demo")!=="1"){const base=P.get("api")||new URL(".",location.href).href.replace(/\/$/,"");
  try{const r=await fetch(base+"/api/health",{cache:"no-store"});if(r.ok&&(await r.json()).status==="ok"){API=base;const rs=await call("/api/rules?lang="+S.lang);rs.forEach(x=>{if(Object.keys(x.values||{}).length)S.thr[x.code]=x.values})}}catch(e){API=null}}
 render()}
boot();
