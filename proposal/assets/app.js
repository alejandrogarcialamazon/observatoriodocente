import {initSurveys} from './surveys.mjs?v=20261228-pedagogy';
'use strict';
import {validateDataset, filterCourses, summarize as summarizeData, hoursLabel, groupAreas, resultCategories} from './data.mjs?v=20261228-pedagogy';
const $ = id => document.getElementById(id);
const nf = new Intl.NumberFormat('es-AR', {maximumFractionDigits:1});
const fmt = n => n == null ? '—' : nf.format(n);
const el = (tag,text,cls) => {const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
const svg = (tag,attrs={}) => {const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n;};
let data, selected=[];
const colors=['#2b666a','#66787d','#b08a4c','#6b7e47','#785b6c'];
function metric(label,value,caption){const n=el('article',null,'metric');n.append(el('div',label,'metric-label'),el('strong',value),el('small',caption));return n;}
function summarize(xs){return summarizeData(data,xs);}
function drawTimeline(xs){
  const box=$('timeline');box.replaceChildren();const years=[...new Set(data.courses.map(c=>c.year))].sort();
  const counts=years.map(y=>xs.filter(c=>c.year===y).length);const max=Math.max(...counts,1);
  const s=svg('svg',{viewBox:'0 0 560 240',role:'img','aria-label':years.map((y,i)=>`${y}: ${counts[i]} cursos`).join('. ')});
  for(let k=0;k<=4;k++){const y=190-k*40;s.append(svg('line',{x1:28,x2:550,y1:y,y2:y,stroke:'#e2e8e7'}));const t=svg('text',{x:18,y:y+5,'text-anchor':'end'});t.textContent=Math.round(max*k/4);s.append(t);}
  years.forEach((year,i)=>{const count=counts[i],height=count/max*155,x=48+i*72;const bar=svg('rect',{x,y:190-height,width:40,height,rx:5,fill:year===2026?'#2b666a':'#95b6b8'});const title=svg('title');title.textContent=`${year}: ${count} cursos`;bar.append(title);s.append(bar);const label=svg('text',{x:x+20,y:217,'text-anchor':'middle'});label.textContent=year;s.append(label);if(count){const n=svg('text',{x:x+20,y:180-height,'text-anchor':'middle',fill:'#24363b'});n.textContent=count;s.append(n);}});box.append(s);
}
function drawOutcomes(summary){
  const box=$('outcomes');box.replaceChildren();
  if(!summary.outcomes||!summary.enrollments){box.append(el('p',!selected.length?'No hay cursos para esta selección.':summary.protected?'Resultados protegidos por tamaño de cohorte o por la regla del complemento.':'No hay resultados disponibles para esta selección.','empty'));return;}
  const o=summary.outcomes,n=summary.enrollments,approved=(o.Aprobado||0)+(o.Promocionado||0);
  box.append(el('p',`${fmt(approved)} de ${fmt(n)} inscripciones figuran como Aprobado o Promocionado. Regular permanece como categoría propia.`,'caption'));
  const rate=el('div',fmt(approved/n*100)+'%','large-rate');rate.append(el('span','aprobado / promocionado'));box.append(rate);
  const categories=resultCategories(summary);
  box.append(el('p',`${fmt(o.Desaprobado||0)} resultados Desaprobado: ${fmt(summary.failed_withdrawals)} con marca B y ${fmt((o.Desaprobado||0)-summary.failed_withdrawals)} sin esa marca. La baja no se interpreta como causa de la desaprobación.`,'caption'));
  const s=svg('svg',{viewBox:'0 0 400 22',class:'result-bar',role:'img','aria-label':'Distribución de resultados'});let offset=0;
  categories.forEach((c,i)=>{const w=c[1]/n*400;s.append(svg('rect',{x:offset,y:0,width:w,height:22,fill:colors[i]}));offset+=w;});box.append(s);
  categories.forEach(c=>{const row=el('div',null,'result-row'),label=el('span',null,'result-label');label.append(el('span',null,'swatch '+c[2]),el('span',c[0]));row.append(label,el('strong',`${fmt(c[1])} · ${fmt(c[1]/n*100)}%`));box.append(row);});
}
function drawSubjects(xs){const box=$('subjects');box.replaceChildren();const map={};for(const c of xs)map[c.subject]=(map[c.subject]||0)+1;const max=Math.max(...Object.values(map),1);for(const [name,n] of Object.entries(map).sort((a,b)=>b[1]-a[1])){const row=el('div',null,'subject-row');row.append(el('span',name),el('strong',`${n} ${n===1?'curso':'cursos'}`));const s=svg('svg',{viewBox:'0 0 400 8','aria-hidden':'true',preserveAspectRatio:'none'});s.append(svg('rect',{x:0,y:0,width:400,height:8,rx:4,fill:'#e9efed'}),svg('rect',{x:0,y:0,width:n/max*400,height:8,rx:4,fill:'#608d91'}));row.append(s);box.append(row);}if(!xs.length)box.append(el('p','Sin cursos para esta selección.','empty'));}
function attendance(summary){
  const box=$('attendance');box.replaceChildren();
  if(!selected.length){box.append(el('p','No hay cursos para esta selección.','empty'));return;}
  if(summary.attendance_sum==null||!summary.attendance_count){
    box.append(el('p',summary.protected?'Asistencia protegida por tamaño de cohorte o por la regla del complemento.':'No hay porcentajes de asistencia disponibles para esta selección.','empty'));return;
  }
  const count=summary.attendance_count,total=summary.enrollments;
  box.append(el('div',fmt(summary.attendance_sum/count)+'%','attend-number'),
    el('div','asistencia media por inscripción con registro','attend-label'),
    el('p',`${fmt(count)} de ${fmt(total)} inscripciones con porcentaje disponible; ${fmt(total-count)} sin registro.`,'caption'),
    el('p',`Cálculo: suma de porcentajes (${fmt(summary.attendance_sum)}) ÷ ${fmt(count)} registros. Se excluyen los vacíos y se incluyen los ceros registrados. No es un promedio por persona única ni por clase.`,'caption'));
  const bar=svg('svg',{viewBox:'0 0 400 14',class:'result-bar','aria-hidden':'true',preserveAspectRatio:'none'});
  bar.append(svg('rect',{x:0,y:0,width:400,height:14,rx:7,fill:'#e9efed'}),svg('rect',{x:0,y:0,width:summary.attendance_sum/count*4,height:14,rx:7,fill:'#2b666a'}));box.append(bar);
}
function showDetail(c){const b=$('detail-content');b.replaceChildren(el('p',`${c.year} / ${c.semester}° CUATRIMESTRE`,'eyebrow'),el('h2',c.subject));b.querySelector('h2').id='detail-title';const lines=[...(c.original_subject!==c.subject?[`Denominación en el historial: ${c.original_subject}`]:[]),`${fmt(c.enrollments)} inscripciones`, `Comisión ${c.division} · ${c.program}`,`Código de curso ${c.id} · ${c.weekday}`,`Inicio ${date(c.start)} · Fin ${date(c.end)}`,`${c.classes} clases previstas · ${c.cancelled} canceladas`,`${hoursLabel(c,fmt)} horas con duración registrada · ${c.duration_missing} clases sin duración disponible`];for(const t of lines)b.append(el('p',t));if(c.small_cohort)b.append(el('p','Cohorte con menos de 10 inscripciones. El recuento es público; los resultados y la asistencia permanecen protegidos.'));else{const n=c.enrollments,pass=(c.outcomes.Aprobado||0)+(c.outcomes.Promocionado||0);b.append(el('p',`${n} inscripciones · ${fmt(pass/n*100)}% aprobado o promocionado.`),el('p',`${fmt(c.outcomes.Desaprobado||0)} resultados Desaprobado: ${fmt(c.failed_withdrawals)} con marca B y ${fmt((c.outcomes.Desaprobado||0)-c.failed_withdrawals)} sin marca B.`),el('p',`Marcas administrativas: B en ${fmt(c.student_states.B)} inscripciones; E en ${fmt(c.student_states.E)}. No indican la fecha de baja o egreso.`));}b.append(el('p','Las horas faltantes no se estiman. La coincidencia de comisión se usa para no duplicar sesiones entre planes.','caption'));$('detail').showModal();}
function date(iso){return iso.split('-').reverse().join('/');}
function courseTable(xs){const body=$('course-rows');body.replaceChildren();for(const c of xs){const row=el('tr'),name=el('td'),button=el('button',c.subject,'course-button');button.type='button';button.addEventListener('click',()=>showDetail(c));name.append(button,el('small',`Comisión ${c.division} · ${c.weekday} · curso ${c.id}`));const period=el('td',`${c.year} · ${c.semester}° cuatr.`);period.append(el('small',`${date(c.start)} – ${date(c.end)}`));const status=el('td');status.append(el('span',c.status,'status'));row.append(name,el('td',c.program),period,el('td',fmt(c.enrollments)),status);body.append(row);}if(!xs.length){const row=el('tr'),cell=el('td','No hay cursos para esta combinación de filtros.','empty');cell.colSpan=5;row.append(cell);body.append(row);}}
function render(){
  selected=filterCourses(data,currentFilters());
  const s=summarize(selected),all=selected.length===data.courses.length;
  $('selection').textContent=`${selected.length} de ${data.courses.length} cursos`;
  $('metrics').replaceChildren(metric('Cursos del historial',fmt(s.courses),`${s.commissions} comisiones coincidentes`),metric('Inscripciones',fmt(s.enrollments),s.enrollments==null?'Protegidas por tamaño de cohorte':'Participaciones en los cursos'),metric(all?'Estudiantes únicos':'Materias',all?fmt(data.summary.unique_students):fmt(new Set(selected.map(c=>c.subject)).size),all?'Código institucional deduplicado':'En la selección actual'),metric('Horas registradas',hoursLabel(s,fmt),`${fmt(s.duration_recorded)} clases con duración disponible`));
  $('coverage').textContent=`Cobertura de horas: ${fmt(s.duration_recorded)} clases con duración efectiva y ${fmt(s.duration_missing)} sin duración disponible. El portal ofrece esta columna en 2026; las horas de años anteriores no se estiman.`;
  drawTimeline(selected);drawOutcomes(s);drawSubjects(selected);attendance(s);courseTable(selected);drawAreas(selected);drawStudentStates(s,all);
}
function drawAreas(courses){
  const box=$('areas');box.replaceChildren();
  for(const area of groupAreas(courses)){
    const item=el('article',null,'area');item.append(el('h3',area.name),el('strong',`${fmt(area.courses)} cursos · ${fmt(area.enrollments)} inscripciones`),el('p',area.subjects.join(' · ')));box.append(item);
  }
  if(!courses.length)box.append(el('p','Sin materias para esta selección.','empty'));
}
function drawStudentStates(summary,all){
  const box=$('student-states');box.replaceChildren();
  if(!selected.length){box.append(el('p','No hay cursos para esta selección.','empty'));return;}
  if(!summary.student_states){box.append(el('p','Desglose administrativo protegido: la selección incluye cohortes pequeñas o totales protegidos.','empty'));return;}
  for(const [label,value,note] of [
    ['Inscripciones con marca B',summary.student_states.B,'Baja registrada; incluye todos los resultados de cursada.'],
    ['Inscripciones con marca E',summary.student_states.E,'Registros con marca de egreso, contados por curso.'],
    ['Personas únicas con marca E',all?summary.graduates_unique:null,all?'Al menos un registro E en el historial completo.':'La cifra de personas únicas se informa solo para el historial completo.']]){
    const item=el('article',null,'state-metric');item.append(el('h3',label),el('strong',fmt(value)),el('p',note));box.append(item);
  }
}
function currentFilters(){return Object.fromEntries(['year','subject','program'].map(id=>[id,$(id).value]));}
function setControls(disabled){for(const id of ['year','subject','program','reset'])$(id).disabled=disabled;}
async function fetchJSON(url){
  const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),10000);
  try{const response=await fetch(url,{credentials:'omit',cache:'no-cache',signal:controller.signal});
    if(!response.ok)throw Error('http');return await response.json();
  }finally{clearTimeout(timer);}
}
async function loadDataset(){
  data=null;selected=[];setControls(true);$('retry').hidden=true;$('error').hidden=true;
  $('snapshot').textContent='Consultando fuente';$('load-status').textContent='Cargando estadísticas…';
  $('metrics').setAttribute('aria-busy','true');
  try{
    data=validateDataset(await fetchJSON(document.querySelector('meta[name="dataset-source"]').content));
    $('period').textContent=`${Math.min(...data.courses.map(c=>c.year))}–${Math.max(...data.courses.map(c=>c.year))}`;
    $('snapshot').textContent='Captura: '+new Intl.DateTimeFormat('es-AR',{dateStyle:'medium',timeZone:'America/Argentina/Buenos_Aires'}).format(new Date(data.captured_at));
    $('dataset-version').textContent=`Conjunto ${data.dataset_version} · Esquema JSON ${data.schema_version}`;
    for(const [id,key] of [['year','year'],['subject','subject'],['program','program']]){
      const select=$(id);select.replaceChildren(el('option',id==='year'?'Todos los años':id==='subject'?'Todas las materias':'Todos los planes'));select.firstChild.value='';
      for(const value of [...new Set(data.courses.map(c=>c[key]))].sort((a,b)=>typeof a==='number'?b-a:a.localeCompare(b,'es'))){const o=el('option',value);o.value=value;select.append(o);}
    }
    const list=el('ol');for(const m of data.methodology)list.append(el('li',m));$('methods').replaceChildren(list);
    setControls(false);render();$('load-status').textContent=`Estadísticas cargadas: ${data.courses.length} cursos. Los filtros afectan los indicadores y el historial.`;
  }catch{
    data=null;selected=[];setControls(true);
    $('snapshot').textContent='Fuente temporalmente no disponible';$('dataset-version').textContent='Conjunto no disponible';
    $('load-status').textContent='Estadísticas no disponibles.';$('error').hidden=false;
    $('error').textContent='No pudimos cargar o validar las estadísticas. Podés reintentar. No se muestran cifras anteriores como si fueran actuales.';
    $('retry').hidden=false;
    for(const id of ['metrics','timeline','outcomes','subjects','attendance','course-rows','coverage','methods','selection','areas','student-states'])$(id).replaceChildren();
  }finally{$('metrics').setAttribute('aria-busy','false');}
}
async function loadRelease(){
  try{const r=await fetchJSON(new URL('./release.json',import.meta.url));
    if(typeof r.version!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(r.published_on))throw Error('release');
    $('web-version').textContent=`Web ${r.version} · Publicación de esta versión: ${date(r.published_on)}`;
  }catch{$('web-version').textContent='Versión web: metadatos no disponibles';}
}
for(const id of ['year','subject','program'])$(id).addEventListener('change',render);
$('reset').addEventListener('click',()=>{for(const id of ['year','subject','program'])$(id).value='';render();});
$('close-detail').addEventListener('click',()=>$('detail').close());
$('retry').addEventListener('click',loadDataset);
$('detail').addEventListener('keydown',event=>{
  if(event.key!=='Tab')return;
  const targets=[...$('detail').querySelectorAll('button:not([disabled]),a[href],select:not([disabled]),[tabindex="0"]')].filter(n=>n.getClientRects().length);
  const first=targets[0],last=targets.at(-1);
  if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
});
function updateNavigation(){
  const active=['#historial','#encuestas','#muestras','#metodologia'].includes(location.hash)?location.hash:'#main';
  for(const link of document.querySelectorAll('.site-header nav a')){
    const current=link.getAttribute('href')===active;link.classList.toggle('active',current);
    if(current)link.setAttribute('aria-current','location');else link.removeAttribute('aria-current');
  }
}
window.addEventListener('hashchange',updateNavigation);updateNavigation();
loadRelease();loadDataset();

const siteHeader=document.querySelector('.site-header');
function measureHeader(){document.documentElement.style.setProperty('--header-height',Math.ceil(siteHeader.getBoundingClientRect().height)+'px');}
measureHeader();
if(typeof ResizeObserver!=='undefined')new ResizeObserver(measureHeader).observe(siteHeader);
window.addEventListener('resize',measureHeader);

initSurveys();
