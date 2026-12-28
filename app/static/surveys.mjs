const $=id=>document.getElementById(id);
const nf=new Intl.NumberFormat('es-AR',{maximumFractionDigits:1});
export function validateSurveys(d){
  const count=n=>{if(!Number.isInteger(n)||n<0)throw Error('Recuento de encuesta inválido');};
  if(d?.schema_version!==1||!Array.isArray(d.groups)||!d.coverage||!/^\d{4}-\d{2}-\d{2}\.\d+$/.test(d.dataset_version))throw Error('Formato de encuestas incompatible');
  count(d.coverage.responses);count(d.coverage.raw_responses);count(d.coverage.duplicate_responses);
  if(d.coverage.raw_responses-d.coverage.duplicate_responses!==d.coverage.responses)throw Error('Encuestas sin conciliar');
  const small=new Set(),published=new Set(),keys=new Set();let total=0;
  for(const g of d.groups){
    if(!['presentation','closing','redhat'].includes(g.kind)||!Number.isInteger(g.year)||!Array.isArray(g.questions)||!Array.isArray(g.topics))throw Error('Grupo incompatible');
    count(g.responses);count(g.forms);total+=g.responses;
    const key=[g.kind,g.year,g.subject,g.instrument].join('|');if(keys.has(key))throw Error('Grupo duplicado');keys.add(key);
    if(g.responses<10&&g.kind!=='redhat')small.add(g.instrument);
    for(const q of g.questions){
      if(q.base!==g.responses||!['single','multiple'].includes(q.mode)||typeof q.published!=='boolean'||!Array.isArray(q.options))throw Error('Base inválida');
      count(q.missing);count(q.unmapped);let sum=0;
      for(const o of q.options){
        if(q.published){count(o.count);if(o.count>q.base-q.missing-q.unmapped)throw Error('Opción excede la base');sum+=o.count;}
        else if(o.count!==null)throw Error('Desglose protegido expuesto');
      }
      if(q.published){published.add(g.instrument);const base=q.base-q.missing-q.unmapped;if(q.mode==='single'?sum!==base:sum<base)throw Error('Opciones sin conciliar');}
    }
    for(const t of g.topics){if(g.questions.every(q=>q.published)){count(t.count);if(t.count>g.responses)throw Error('Tema excede base');}else if(t.count!==null)throw Error('Tema protegido expuesto');}
  }
  if(total!==d.coverage.responses||[...small].some(i=>published.has(i)))throw Error('Totales o protección incompatibles');
  return d;
}
export function summarizeSurveys(d,year=''){
  const groups=d.groups.filter(g=>!year||String(g.year)===String(year));
  const result={groups,counts:{presentation:0,closing:0,redhat:0},questions:new Map(),topics:new Map()};
  for(const g of groups){
    result.counts[g.kind]+=g.responses;
    for(const q of g.questions){
      const key=g.instrument+'|'+q.id;
      if(!result.questions.has(key))result.questions.set(key,{...q,instrument:g.instrument,kind:g.kind,base:0,missing:0,unmapped:0,options:q.options.map(o=>({...o,count:0})),published:true});
      const target=result.questions.get(key);target.base+=q.base;target.missing+=q.missing;target.unmapped+=q.unmapped;target.published&&=q.published;
      q.options.forEach((o,i)=>{target.options[i].count+=o.count??0;});
    }
    for(const t of g.topics){const x=result.topics.get(t.id)||{...t,count:0,base:0,published:true};x.count+=t.count??0;x.base+=g.responses;x.published&&=t.count!==null;result.topics.set(t.id,x);}
  }
  // Hidden data is never converted into a visible zero during aggregation.
  for(const q of result.questions.values())if(!q.published)q.options.forEach(o=>o.count=null);
  for(const t of result.topics.values())if(!t.published)t.count=null;
  return result;
}
function el(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n;}
function clear(id){const n=$(id);n.replaceChildren();return n;}
function bars(container,q){
  const article=el('article',null,'survey-question');article.append(el('h4',q.label));
  if(!q.published){article.append(el('p','Desglose protegido por tamaño de grupo.','caption'));container.append(article);return;}
  article.append(el('p',`${q.base} respuestas · ${q.missing} sin dato · ${q.unmapped} no clasificadas${q.mode==='multiple'?' · selección múltiple':''}`,'caption'));
  for(const option of q.options){
    const row=el('div',null,'survey-option'),label=el('span',option.label),value=el('strong',`${option.count} / ${q.base} · ${nf.format(q.base?100*option.count/q.base:0)}%`);
    const meter=el('meter');meter.min=0;meter.max=Math.max(1,q.base);meter.value=option.count;meter.setAttribute('aria-label',`${q.label}: ${option.label}, ${option.count} de ${q.base}`);
    row.append(label,value,meter);article.append(row);
  }
  container.append(article);
}
function render(d){
  const year=$('survey-year').value,s=summarizeSurveys(d,year);
  $('survey-status').textContent=`${Object.values(s.counts).reduce((a,b)=>a+b,0)} respuestas en la selección · encuestas independientes del filtro de cursos.`;
  const metrics=clear('survey-metrics');
  for(const [kind,label] of [['presentation','Presentación'],['closing','Cierre'],['redhat','Solicitudes Red Hat']]){const n=el('div',null,'state-metric');n.append(el('h3',label),el('strong',String(s.counts[kind])),el('p','Respuestas, no personas únicas.'));metrics.append(n);}
  const intro=clear('survey-presentation');
  for(const [instrument,label] of [['levels-v1','Escala inicial: Ninguno / Bajo / Medio / Alto'],['levels-v2','Escala descriptiva desde 2026: selección múltiple']]){
    const qs=[...s.questions.values()].filter(q=>q.kind==='presentation'&&q.instrument===instrument);if(!qs.length)continue;
    const block=el('div',null,'survey-instrument');block.append(el('h3',label));
    if(instrument==='levels-v2')block.append(el('p','Cada opción se cuenta una vez por respuesta. Los porcentajes pueden sumar más de 100%; no se equiparan a la escala anterior.','caption'));
    const grid=el('div',null,'survey-question-grid');qs.forEach(q=>bars(grid,q));block.append(grid);intro.append(block);
  }
  if(!intro.children.length)intro.append(el('p','No hay encuestas de presentación en este año.','empty'));
  const closing=clear('survey-closing');[...s.questions.values()].filter(q=>q.kind==='closing').forEach(q=>bars(closing,q));
  if(!closing.children.length)closing.append(el('p','No hay encuestas de cierre en este año.','empty'));
  const topics=clear('survey-topics');
  for(const t of s.topics.values()){const p=el('p',null,'survey-topic');p.append(el('span',t.label),el('strong',t.published?`${t.count} / ${t.base}`:'Protegido'));topics.append(p);}
  const tbody=clear('survey-coverage');
  for(const g of s.groups){const row=el('tr');for(const text of [g.year,({presentation:'Presentación',closing:'Cierre',redhat:'Red Hat'})[g.kind],g.subject,g.instrument.startsWith('levels')?(g.instrument==='levels-v1'?'Inicial':'Descriptiva múltiple'):'—',g.forms,g.responses])row.append(el('td',String(text)));tbody.append(row);}
  const rh=clear('survey-redhat');
  for(const g of s.groups.filter(g=>g.kind==='redhat')){const row=el('p',null,'survey-topic');row.append(el('span',`${g.year} · ${g.forms} formularios`),el('strong',`${g.responses} solicitudes`));rh.append(row);}
  if(!rh.children.length)rh.append(el('p','No hay solicitudes a Red Hat en este año.','empty'));
  const c=d.coverage;$('survey-provenance').textContent=`Captura: ${d.captured_on} · conjunto ${d.dataset_version} · ${c.workbooks} planillas / ${c.survey_sheets} hojas de respuestas. Registros entre ${c.first_response_on} y ${c.last_response_on}. ${c.duplicate_responses} respuestas exactas duplicadas excluidas. ${c.auxiliary_rows} filas auxiliares archivadas fuera de las estadísticas.`;
}
export function initSurveys(){
  let document;const button=$('survey-retry'),select=$('survey-year');
  select.addEventListener('change',()=>render(document));button.addEventListener('click',load);
  async function load(){
    select.disabled=true;button.hidden=true;$('survey-error').hidden=true;$('survey-status').textContent='Cargando encuestas…';
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),12000);
    try{
      const source=globalThis.document.querySelector('meta[name="survey-source"]').content;
      const response=await fetch(source,{signal:controller.signal,cache:'no-cache'});if(!response.ok)throw Error('Encuestas no disponibles');
      document=validateSurveys(await response.json());select.replaceChildren(new Option('Todos los años',''));
      [...new Set(document.groups.map(g=>g.year))].sort().forEach(y=>select.append(new Option(String(y),String(y))));
      select.disabled=false;render(document);
    }catch{
      for(const id of ['survey-metrics','survey-presentation','survey-closing','survey-topics','survey-redhat','survey-coverage'])clear(id);
      $('survey-error').textContent='No se pudieron cargar las encuestas. Podés reintentar; las estadísticas de cursos siguen disponibles.';$('survey-error').hidden=false;button.hidden=false;$('survey-status').textContent='Encuestas sin cargar.';
    }finally{clearTimeout(timeout);}
  }
  load();
}
