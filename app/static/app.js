'use strict';
const $ = id => document.getElementById(id);
const nf = new Intl.NumberFormat('es-AR', {maximumFractionDigits:1});
const fmt = n => n == null ? '—' : nf.format(n);
const el = (tag,text,cls) => {const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;};
const svg = (tag,attrs={}) => {const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n;};
let data, selected=[];
const sum=(xs,key)=>xs.reduce((n,x)=>n+(x[key]||0),0);
const colors=['#315fdd','#a6b5c9','#68c9b3','#e6b56c'];
function metric(label,value,caption){const n=el('article',null,'metric');n.append(el('div',label,'metric-label'),el('strong',value),el('small',caption));return n;}
function summarize(xs){
  if(xs.length===data.courses.length)return data.summary;
  const grouped=[...new Map(xs.map(c=>[c.group,c])).values()];
  const hidden=xs.some(c=>c.small_cohort);
  const outcomes={};if(!hidden)for(const c of xs)for(const [k,v] of Object.entries(c.outcomes||{}))outcomes[k]=(outcomes[k]||0)+v;
  return {courses:xs.length,commissions:grouped.length,enrollments:hidden?null:sum(xs,'enrollments'),
    outcomes:hidden?null:outcomes,attendance_sum:hidden?null:sum(xs,'attendance_sum'),
    attendance_count:hidden?null:sum(xs,'attendance_count'),minutes:sum(grouped,'minutes'),
    duration_recorded:sum(grouped,'duration_recorded'),duration_missing:sum(grouped,'duration_missing')};
}
function drawTimeline(xs){
  const box=$('timeline');box.replaceChildren();const years=[...new Set(data.courses.map(c=>c.year))].sort();
  const counts=years.map(y=>xs.filter(c=>c.year===y).length);const max=Math.max(...counts,1);
  const s=svg('svg',{viewBox:'0 0 560 240',role:'img','aria-label':years.map((y,i)=>`${y}: ${counts[i]} cursos`).join('. ')});
  for(let k=0;k<=4;k++){const y=190-k*40;s.append(svg('line',{x1:28,x2:550,y1:y,y2:y,stroke:'#e8edf5'}));const t=svg('text',{x:18,y:y+5,'text-anchor':'end'});t.textContent=Math.round(max*k/4);s.append(t);}
  years.forEach((year,i)=>{const count=counts[i],height=count/max*155,x=48+i*72;const bar=svg('rect',{x,y:190-height,width:40,height,rx:5,fill:year===2026?'#315fdd':'#a8bde9'});const title=svg('title');title.textContent=`${year}: ${count} cursos`;bar.append(title);s.append(bar);const label=svg('text',{x:x+20,y:217,'text-anchor':'middle'});label.textContent=year;s.append(label);if(count){const n=svg('text',{x:x+20,y:180-height,'text-anchor':'middle',fill:'#172c48'});n.textContent=count;s.append(n);}});box.append(s);
}
function drawOutcomes(summary){
  const box=$('outcomes');box.replaceChildren();
  if(!summary.outcomes||!summary.enrollments){box.append(el('p',selected.length?'Resultados protegidos: la selección incluye una cohorte de menos de 10 inscripciones. Elegí otro filtro para consultar resultados agregados.':'No hay cursos para esta selección.','empty'));return;}
  const o=summary.outcomes,n=summary.enrollments,approved=(o.Aprobado||0)+(o.Promocionado||0);
  const rate=el('div',fmt(approved/n*100)+'%','large-rate');rate.append(el('span','aprobado / promocionado'));box.append(rate);
  const categories=[['Aprobado / promocionado',approved,'approved'],['Desaprobado',o.Desaprobado||0,'failed'],['Regular',o.Regular||0,'regular']];
  const other=n-categories.reduce((s,c)=>s+c[1],0);if(other)categories.push(['Otros estados',other,'other']);
  const s=svg('svg',{viewBox:'0 0 400 22',class:'result-bar',role:'img','aria-label':'Distribución de resultados'});let offset=0;
  categories.forEach((c,i)=>{const w=c[1]/n*400;s.append(svg('rect',{x:offset,y:0,width:w,height:22,fill:colors[i]}));offset+=w;});box.append(s);
  categories.forEach(c=>{const row=el('div',null,'result-row'),label=el('span',null,'result-label');label.append(el('span',null,'swatch '+c[2]),el('span',c[0]));row.append(label,el('strong',`${fmt(c[1])} · ${fmt(c[1]/n*100)}%`));box.append(row);});
}
function drawSubjects(xs){const box=$('subjects');box.replaceChildren();const map={};for(const c of xs)map[c.subject]=(map[c.subject]||0)+1;const max=Math.max(...Object.values(map),1);for(const [name,n] of Object.entries(map).sort((a,b)=>b[1]-a[1])){const row=el('div',null,'subject-row');row.append(el('span',name),el('strong',`${n} ${n===1?'curso':'cursos'}`));const s=svg('svg',{viewBox:'0 0 400 8','aria-hidden':'true',preserveAspectRatio:'none'});s.append(svg('rect',{x:0,y:0,width:400,height:8,rx:4,fill:'#edf2fa'}),svg('rect',{x:0,y:0,width:n/max*400,height:8,rx:4,fill:'#7199de'}));row.append(s);box.append(row);}if(!xs.length)box.append(el('p','Sin cursos para esta selección.','empty'));}
function attendance(summary){const box=$('attendance');box.replaceChildren();if(summary.attendance_sum==null||!summary.attendance_count){box.append(el('p','Asistencia no disponible para esta selección o protegida por tamaño de cohorte.','empty'));return;}box.append(el('div',fmt(summary.attendance_sum/summary.attendance_count)+'%','attend-number'),el('div','asistencia media registrada','attend-label'),el('p',`${fmt(summary.attendance_count)} inscripciones con porcentaje disponible.`,'caption'));const s=svg('svg',{viewBox:'0 0 400 14',class:'result-bar','aria-hidden':'true',preserveAspectRatio:'none'});s.append(svg('rect',{x:0,y:0,width:400,height:14,rx:7,fill:'#edf2fa'}),svg('rect',{x:0,y:0,width:summary.attendance_sum/summary.attendance_count*4,height:14,rx:7,fill:'#68c9b3'}));box.append(s);}
function showDetail(c){const b=$('detail-content');b.replaceChildren(el('p',`${c.year} / ${c.semester}° CUATRIMESTRE`,'eyebrow'),el('h2',c.subject));const lines=[`Comisión ${c.division} · ${c.program}`,`Código de curso ${c.id} · ${c.weekday}`,`Inicio ${date(c.start)} · Fin ${date(c.end)}`,`${c.classes} clases previstas · ${c.cancelled} canceladas`,`${fmt(c.minutes/60)} horas con duración registrada · ${c.duration_missing} clases sin duración disponible`];for(const t of lines)b.append(el('p',t));if(c.small_cohort)b.append(el('p','Cohorte con menos de 10 inscripciones. Sus resultados y asistencia individuales no se exponen.'));else{const n=c.enrollments,pass=(c.outcomes.Aprobado||0)+(c.outcomes.Promocionado||0);b.append(el('p',`${n} inscripciones · ${fmt(pass/n*100)}% aprobado o promocionado.`));}b.append(el('p','Las horas faltantes no se estiman. La coincidencia de comisión se usa para no duplicar sesiones entre planes.','caption'));$('detail').showModal();}
function date(iso){return iso.split('-').reverse().join('/');}
function courseTable(xs){const body=$('course-rows');body.replaceChildren();for(const c of xs){const row=el('tr'),name=el('td'),button=el('button',c.subject,'course-button');button.type='button';button.addEventListener('click',()=>showDetail(c));name.append(button,el('small',`Comisión ${c.division} · ${c.weekday} · curso ${c.id}`));const period=el('td',`${c.year} · ${c.semester}° cuatr.`);period.append(el('small',`${date(c.start)} – ${date(c.end)}`));const status=el('td');status.append(el('span',c.status,'status'));row.append(name,el('td',c.program),period,el('td',c.small_cohort?'<10':fmt(c.enrollments)),status);body.append(row);}if(!xs.length){const row=el('tr'),cell=el('td','No hay cursos para esta combinación de filtros.','empty');cell.colSpan=5;row.append(cell);body.append(row);}}
function render(){
  selected=data.courses.filter(c=>(!$('year').value||c.year===Number($('year').value))&&(!$('subject').value||c.subject===$('subject').value)&&(!$('program').value||c.program===$('program').value));
  const s=summarize(selected),all=selected.length===data.courses.length;
  $('selection').textContent=`${selected.length} de ${data.courses.length} cursos`;
  $('metrics').replaceChildren(metric('Cursos del historial',fmt(s.courses),`${s.commissions} comisiones coincidentes`),metric('Inscripciones',fmt(s.enrollments),s.enrollments==null?'Protegidas por tamaño de cohorte':'Participaciones en los cursos'),metric(all?'Estudiantes únicos':'Materias',all?fmt(data.summary.unique_students):fmt(new Set(selected.map(c=>c.subject)).size),all?'Código institucional deduplicado':'En la selección actual'),metric('Horas registradas',fmt(s.minutes/60),`${fmt(s.duration_recorded)} clases con duración disponible`));
  $('coverage').textContent=`Cobertura de horas: ${fmt(s.duration_recorded)} clases con duración efectiva y ${fmt(s.duration_missing)} sin duración disponible. El portal ofrece esta columna en 2026; las horas de años anteriores no se estiman.`;
  drawTimeline(selected);drawOutcomes(s);drawSubjects(selected);attendance(s);courseTable(selected);
}
function exportCSV(){const cells=v=>{let s=String(v??'');if(/^[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';};const rows=[['Código curso','Materia','Comisión','Carrera / plan','Inicio','Fin','Inscripciones públicas','Estado'],...selected.map(c=>[c.id,c.subject,c.division,c.program,c.start,c.end,c.small_cohort?'<10':c.enrollments,c.status])];const a=el('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(r=>r.map(cells).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}));a.download='historial-docente-publico.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);}
async function init(){try{const r=await fetch('/api/stats',{credentials:'omit'});if(!r.ok)throw Error('http');data=await r.json();$('snapshot').textContent='Relevado el '+new Intl.DateTimeFormat('es-AR',{dateStyle:'medium',timeZone:'America/Argentina/Buenos_Aires'}).format(new Date(data.captured_at));for(const [id,key] of [['year','year'],['subject','subject'],['program','program']]){const values=[...new Set(data.courses.map(c=>c[key]))].sort((a,b)=>typeof a==='number'?b-a:a.localeCompare(b,'es'));for(const v of values){const o=el('option',v);o.value=v;$(id).append(o);}$(id).addEventListener('change',render);}const list=el('ol');for(const m of data.methodology)list.append(el('li',m));$('methods').append(list);$('reset').addEventListener('click',()=>{for(const id of ['year','subject','program'])$(id).value='';render();});$('export').addEventListener('click',exportCSV);$('close-detail').addEventListener('click',()=>$('detail').close());render();}catch(e){$('snapshot').textContent='Fuente temporalmente no disponible';$('error').hidden=false;$('error').textContent='No pudimos cargar las estadísticas. Volvé a intentar en unos minutos.';$('export').disabled=true;}}
init();
