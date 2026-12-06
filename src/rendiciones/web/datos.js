const HOY=(()=>{const d=new Date(new Date().toLocaleString("en-US",{timeZone:"America/Lima"}));return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`})();
const shift=n=>{const d=new Date(HOY+"T00:00:00");d.setDate(d.getDate()+n);return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`};
const SAMPLE=(()=>{
 const E=["Ana Quispe","Bruno Cárdenas","Carla Ríos","Diego Paz","Elena Soto","Fabián Rojas","Gina Torres","Hugo Vera","Inés Luna","Joel Campos"];
 const base={transporte:[24,35,42,56,63,71,48,77],alimentacion:[38,46,52,64,78,95,110,88],hospedaje:[180,220,260,295,310,340,240,275]};
 const cats=Object.keys(base),r=[];
 for(let i=0;i<40;i++){const c=cats[i%3];r.push({id:"R-"+String(i+1).padStart(3,"0"),employee:E[i%10],date:shift(-(33-(8+(i*7)%22))),category:c,amount:base[c][(i*5)%8]+(i%4)*.5,doc:`F001-${String(200+i).padStart(6,"0")}`,auth:""})}
 const set=(n,o)=>Object.assign(r[n-1],o);
 set(2,{category:"alimentacion",amount:146.8});set(6,{category:"hospedaje",amount:1850});set(9,{category:"transporte",amount:112});set(11,{category:"hospedaje",amount:420});
 set(14,{category:"alimentacion",amount:133});set(17,{category:"capacitacion",amount:90});set(20,{doc:"BOLETA 77"});set(23,{category:"hospedaje",amount:1620});
 set(27,{category:"transporte",amount:96});set(31,{category:"hospedaje",amount:388});set(35,{doc:"F1-22"});
 set(8,{doc:r[3].doc});set(12,{date:shift(-45)});set(18,{employee:""});set(29,{date:shift(6)});set(38,{doc:r[24].doc});
 return r})();
const RULES=[
 {code:"CAMPOS",step:"validate",name:{es:"Campos completos",en:"Required fields"},check:{es:"Empleado, fecha, categoría, monto y comprobante no pueden estar vacíos.",en:"Employee, date, category, amount and receipt cannot be empty."},ok:"Ana Quispe · F001-000200",bad:{es:"Empleado en blanco",en:"Blank employee"},effect:"reject"},
 {code:"FECHA",step:"validate",name:{es:"Fecha admisible",en:"Admissible date"},check:{es:"La fecha no es futura ni supera el plazo en días.",en:"The date is not in the future nor older than the limit."},ok:"2026-11-20",bad:{es:"2026-10-19 (45 días)",en:"2026-10-19 (45 days)"},effect:"reject",values:{dias:30}},
 {code:"TOPE",step:"rules",name:{es:"Tope por categoría",en:"Category cap"},check:{es:"El monto no supera el tope: alimentación por día, transporte, hospedaje por noche.",en:"Amount within cap: meals per day, transport, lodging per night."},ok:"transporte S/ 56,00",bad:{es:"alimentacion S/ 146,80",en:"alimentacion S/ 146.80"},effect:"divert",values:{alimentacion:120,transporte:80,hospedaje:350}},
 {code:"DUP",step:"rules",name:{es:"Comprobante repetido",en:"Duplicate receipt"},check:{es:"El mismo comprobante no se rindió antes en el archivo.",en:"The same receipt was not claimed earlier in the file."},ok:"F001-000231",bad:{es:"F001-000203 dos veces",en:"F001-000203 twice"},effect:"reject"},
 {code:"COMPROBANTE",step:"validate",name:{es:"Formato de comprobante",en:"Receipt format"},check:{es:"Serie F, B o E con tres dígitos, guion y hasta ocho dígitos.",en:"Series F, B or E with three digits, hyphen, up to eight digits."},ok:"F001-000231",bad:{es:"BOLETA 77",en:"BOLETA 77"},effect:"divert"},
 {code:"AUTORIZ",step:"rules",name:{es:"Autorización",en:"Authorisation"},check:{es:"Montos mayores al umbral necesitan autorización.",en:"Amounts above the threshold need authorisation."},ok:"S/ 1 400,00",bad:{es:"S/ 1 850,00 sin autorización",en:"S/ 1 850.00 without authorisation"},effect:"divert",values:{monto:1500}},
 {code:"CATEG",step:"validate",name:{es:"Categoría reconocida",en:"Known category"},check:{es:"Solo alimentacion, transporte u hospedaje.",en:"Only alimentacion, transporte or hospedaje."},ok:"hospedaje",bad:{es:"capacitacion",en:"capacitacion"},effect:"divert"}];
