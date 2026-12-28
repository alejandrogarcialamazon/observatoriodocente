"""Survey normalization and an allowlisted, non-identifying public projection."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
import json
import re
import unicodedata

KINDS={'presentation','closing','redhat'}
LEVELS=['Ninguno','Bajo','Medio','Alto']
NEW_LEVELS=['Ninguno','Inicial','Intermedio','Avanzado']
CLOSING={
 'support':('Acompañamiento',2,['Sí, siempre tuve espacio para consultar o pedir ayuda']),
 'contents':('Contenidos',3,['Claros y aplicables']),
 'practice':('Aporte de la práctica',6,['Sí, totalmente','No mucho, me faltó tiempo o acompañamiento']),
 'application':('Aplicación al mundo IT',7,['Sí, me dio herramientas concretas','Más o menos, algo aprendí']),
 'communication':('Comunicación',11,['Clara y directa','Podría haber sido más fluida','A veces sentí que no podía expresar mis dudas']),
}
TOPICS={'labs':('Práctica y laboratorios',r'practic|laboratorio'),
 'pace':('Tiempo y ritmo',r'tiempo|ritmo|lento|rapid|velocidad'),
 'examples':('Ejemplos y casos',r'ejemplo|caso'),
 'materials':('Materiales y recursos',r'material|recurso|video|documentacion'),
 'assessment':('Evaluación',r'evaluacion|examen|parcial|final'),
 'tools':('Herramientas',r'herramienta|simulador|packet tracer|gns3')}
def fold(s):return ''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')
def digest(d):return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def survey_date(value):
 try:return (datetime(1899,12,30)+timedelta(days=float(value))).date().isoformat()
 except (ValueError,TypeError):return datetime.fromisoformat(str(value)).date().isoformat()
def definition(kind,instrument):
 if kind=='redhat':return []
 if kind=='closing':
  return [{'id':k,'label':label,'options':options,'mode':'single','column':col} for k,(label,col,options) in CLOSING.items()]
 if instrument=='levels-v1':
  return [{'id':id,'label':label,'options':LEVELS,'mode':'single','column':col} for col,id,label in [(3,'networking','Networking'),(4,'linux','Linux'),(5,'windows','Windows'),(6,'docker','Docker')]]
 return [{'id':'networking','label':'Networking','options':NEW_LEVELS,'mode':'multiple','column':3},
         {'id':'linux','label':'Linux','options':NEW_LEVELS,'mode':'multiple','column':4},
         {'id':'os','label':'Entorno para cursar','options':['Windows','Linux','macOS','Virtualización / WSL2'],'mode':'multiple','column':5}]

def normalize_sources(sources,captured_on):
 if not sources or len({s['id'] for s in sources})!=len(sources):raise ValueError('Duplicate or empty source list')
 buckets=defaultdict(list);forms=defaultdict(set);seen=set();duplicate_rows=0;aux_rows=0;aux_sheets=0;raw_rows=0;dates=[];normalized=[]
 for source in sources:
  title=fold(source['title']);kind='redhat' if 'redhat' in title else 'closing' if 'cierre' in title else 'presentation' if 'presentacion' in title else None
  if not kind:raise ValueError('Unclassified source')
  subject='Sistemas Operativos I' if 'operativos' in title else 'Redes de Datos II' if 'datos ii' in title else 'Redes de Datos I' if 'redes' in title else 'Sin materia acreditada'
  source_record={'id':source['id'],'sha256':source['sha256'],'title':source['title'],'sheets':source['sheets'],'responses':[]}
  for sheet in source['sheets']:
   if not sheet['rows']:continue
   headers=sheet['rows'][0]['values']
   if not headers or headers[0]!='Marca temporal':aux_sheets+=1;aux_rows+=len(sheet['rows'])-1;continue
   if len(headers)<3 or headers[1]!='Dirección de correo electrónico':raise ValueError('Unknown response structure')
   instrument='closing-v1' if kind=='closing' else 'requests-v1' if kind=='redhat' else 'levels-v2' if 'conocimientos de networking / redes' in fold(headers[3]) else 'levels-v1'
   for row in sheet['rows'][1:]:
    values=row['values'];raw_rows+=1
    if not values or not values[0]:raise ValueError('Missing response date')
    date=survey_date(values[0]);year=int(date[:4]);dates.append(date)
    if not 2020<=year<=int(captured_on[:4]) or date>captured_on:raise ValueError('Out-of-range response date')
    named=[(h.strip(),values[j] if j<len(values) else '') for j,h in enumerate(headers) if h.strip()]
    fingerprint=digest(named)
    record={'sheet':sheet['sheet_name'],'row':row['row'],'submitted_on':date,'kind':kind,'instrument':instrument,'fingerprint':fingerprint,'duplicate':fingerprint in seen,'values':values,'headers':headers}
    source_record['responses'].append(record)
    if fingerprint in seen:duplicate_rows+=1;continue
    seen.add(fingerprint);key=(kind,year,subject,instrument);buckets[key].append(values);forms[key].add(source['id'])
  normalized.append(source_record)
 # Suppress every detailed group sharing an instrument if a small group could be recovered by subtraction.
 suppressed={key[3] for key,rows in buckets.items() if len(rows)<10 and key[0]!='redhat'}
 groups=[]
 for key,rows in sorted(buckets.items()):
  kind,year,subject,instrument=key;n=len(rows);questions=[]
  for q in definition(kind,instrument):
   counts=Counter();missing=0;unmapped=0
   for row in rows:
    value=str(row[q['column']]).strip() if len(row)>q['column'] else ''
    if not value:missing+=1;continue
    if instrument=='levels-v2':
     if q['id']=='os':
      # Match full controlled options; commas inside labels are not separators.
      tokens={'Windows':'Windows (10 / 11)','Linux':'Linux (Ubuntu, Debian, Fedora, etc.)','macOS':'macOS','Virtualización / WSL2':'Tengo posibilidad de usar máquinas virtuales / WSL2 sin problemas'}
      matches=[label for label,token in tokens.items() if token in value]
     else:matches=[option for option in q['options'] if re.search(r'(?:^|, )'+re.escape(option)+':',value)]
    else:matches=[value] if value in q['options'] else []
    if not matches:unmapped+=1
    counts.update(set(matches))
   safe=instrument not in suppressed
   questions.append({'id':q['id'],'label':q['label'],'mode':q['mode'],'base':n,'missing':missing,'unmapped':unmapped,
      'options':[{'label':o,'count':counts[o] if safe else None} for o in q['options']], 'published':safe})
  topics=[]
  if kind=='closing':
   texts=[' '.join(str(row[c]) for c in [8,10,12,13] if len(row)>c) for row in rows]
   topics=[{'id':id,'label':label,'count':sum(bool(re.search(pattern,fold(t))) for t in texts) if instrument not in suppressed else None} for id,(label,pattern) in TOPICS.items()]
  groups.append({'kind':kind,'year':year,'subject':subject,'instrument':instrument,'responses':n,'forms':len(forms[key]),'questions':questions,'topics':topics})
 public={'schema_version':1,'dataset_version':captured_on+'.1','captured_on':captured_on,
  'coverage':{'workbooks':len(sources),'survey_sheets':sum(1 for s in sources for t in s['sheets'] if t['rows'] and t['rows'][0]['values'][0]=='Marca temporal'),'auxiliary_sheets':aux_sheets,'auxiliary_rows':aux_rows,
   'raw_responses':raw_rows,'duplicate_responses':duplicate_rows,'responses':len(seen),'first_response_on':min(dates),'last_response_on':max(dates)},'groups':groups}
 validate_surveys(public)
 return public,normalized

def validate_surveys(d):
 def exact(obj,keys):
  if not isinstance(obj,dict) or set(obj)!=set(keys.split()):raise ValueError('Unexpected survey fields')
 def number(n):
  if type(n)!=int or n<0:raise ValueError('Invalid survey count')
 exact(d,'schema_version dataset_version captured_on coverage groups')
 if d['schema_version']!=1 or not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.\d+',d['dataset_version']):raise ValueError('Unsupported survey schema')
 datetime.fromisoformat(d['captured_on'])
 c=d['coverage'];exact(c,'workbooks survey_sheets auxiliary_sheets auxiliary_rows raw_responses duplicate_responses responses first_response_on last_response_on')
 for k in ['workbooks','survey_sheets','auxiliary_sheets','auxiliary_rows','raw_responses','duplicate_responses','responses']:number(c[k])
 if c['raw_responses']-c['duplicate_responses']!=c['responses']:raise ValueError('Survey reconciliation failed')
 if not c['first_response_on']<=c['last_response_on']<=d['captured_on']:raise ValueError('Invalid coverage dates')
 identities=set();small=set();published=set()
 for g in d['groups']:
  exact(g,'kind year subject instrument responses forms questions topics')
  if g['kind'] not in KINDS or type(g['year'])!=int or not 2020<=g['year']<=int(d['captured_on'][:4]):raise ValueError('Invalid survey group')
  if g['subject'] not in ['Sistemas Operativos I','Redes de Datos I','Redes de Datos II','Sin materia acreditada']:raise ValueError('Invalid survey subject')
  if g['instrument'] not in {'presentation':{'levels-v1','levels-v2'},'closing':{'closing-v1'},'redhat':{'requests-v1'}}[g['kind']]:raise ValueError('Wrong survey instrument')
  key=(g['kind'],g['year'],g['subject'],g['instrument'])
  if key in identities:raise ValueError('Duplicate group')
  identities.add(key);number(g['responses']);number(g['forms'])
  if g['responses']<10 and g['kind']!='redhat':small.add(g['instrument'])
  defs=definition(g['kind'],g['instrument'])
  if len(g['questions'])!=len(defs):raise ValueError('Missing survey questions')
  for q,spec in zip(g['questions'],defs):
   exact(q,'id label mode base missing unmapped options published')
   if any(q[k]!=spec[k] for k in ['id','label','mode']) or q['base']!=g['responses'] or type(q['published'])!=bool:raise ValueError('Question mismatch')
   number(q['missing']);number(q['unmapped'])
   if q['missing']+q['unmapped']>q['base'] or len(q['options'])!=len(spec['options']):raise ValueError('Invalid response base')
   for o,label in zip(q['options'],spec['options']):
    exact(o,'label count')
    if o['label']!=label:raise ValueError('Unapproved public answer label')
    if q['published']:
     number(o['count'])
     if o['count']>q['base']-q['missing']-q['unmapped']:raise ValueError('Option exceeds response base')
    elif o['count'] is not None:raise ValueError('Suppressed survey leaked')
   if q['published']:
    published.add(g['instrument']);total=sum(o['count'] for o in q['options']);base=q['base']-q['missing']-q['unmapped']
    if (q['mode']=='single' and total!=base) or (q['mode']=='multiple' and total<base):raise ValueError('Survey answers do not reconcile')
  expected=list(TOPICS) if g['kind']=='closing' else []
  if len(g['topics'])!=len(expected):raise ValueError('Unexpected topics')
  for t,id in zip(g['topics'],expected):
   exact(t,'id label count')
   if t['id']!=id or t['label']!=TOPICS[id][0]:raise ValueError('Unapproved topic')
   safe=all(q['published'] for q in g['questions'])
   if safe:
    number(t['count'])
    if t['count']>g['responses']:raise ValueError('Topic exceeds base')
   elif t['count'] is not None:raise ValueError('Suppressed topic leaked')
 if small&published:raise ValueError('Complement privacy guard failed')
 if sum(g['responses'] for g in d['groups'])!=c['responses']:raise ValueError('Survey totals mismatch')
 return {'status':'passed','responses':c['responses'],'groups':len(d['groups']),'checks':['allowlisted-fields','controlled-labels','counts','denominators','no-free-text','small-group-complements','coverage']}
