from copy import deepcopy
import json,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.surveys import normalize_sources,validate_surveys,definition
from app import main

PUBLIC=json.loads((Path(__file__).resolve().parents[1]/'data/survey-snapshot.json').read_text())
def synthetic(n=10,title='Presentación Sistemas Operativos I',v2=False,year=2025):
 headers=['Marca temporal','Dirección de correo electrónico','Espacio de Presentación','Conocimientos de Networking / Redes' if v2 else '¿Tienes conocimientos de Networking?','Linux','Windows','Docker']
 from datetime import datetime
 serial=(datetime(year,3,1)-datetime(1899,12,30)).days
 rows=[{'row':1,'values':headers}]+[{'row':i+2,'values':[str(serial+i/100),'learner@example.invalid','<script>private text</script>', 'Inicial: básico, Intermedio: configuré redes' if v2 else 'Bajo','Ninguno: Nunca usé la terminal' if v2 else 'Ninguno','Windows (10 / 11), Tengo posibilidad de usar máquinas virtuales / WSL2 sin problemas' if v2 else 'Medio','Ninguno']} for i in range(n)]
 return {'id':'synthetic-'+str(year),'sha256':'0'*64,'title':title,'sheets':[{'sheet_name':'Respuestas','sheet_id':'1','rows':rows}]}
class SurveyTests(unittest.TestCase):
 def test_current_projection_reconciles_and_has_only_controlled_labels(self):
  self.assertEqual(validate_surveys(PUBLIC)['status'],'passed')
  self.assertEqual(PUBLIC['coverage']['responses'],464)
  self.assertEqual({k:sum(g['responses'] for g in PUBLIC['groups'] if g['kind']==k) for k in ['presentation','closing','redhat']},{'presentation':258,'closing':102,'redhat':104})
 def test_raw_identity_and_free_text_never_enter_public_projection(self):
  p,private=normalize_sources([synthetic()],'2026-12-28')
  self.assertNotIn('learner@',json.dumps(p));self.assertNotIn('script',json.dumps(p));self.assertIn('learner@',json.dumps(private))
 def test_small_group_and_complement_are_suppressed(self):
  p,_=normalize_sources([synthetic(9),synthetic(20,year=2026)],'2026-12-28')
  self.assertTrue(all(not q['published'] and all(o['count'] is None for o in q['options']) for g in p['groups'] for q in g['questions']))
  d=deepcopy(p);d['groups'][1]['questions'][0]['published']=True
  with self.assertRaises(ValueError):validate_surveys(d)
 def test_multiple_selection_does_not_become_highest_level_or_split_commas_inside_labels(self):
  p,_=normalize_sources([synthetic(v2=True)],'2026-12-28');qs=p['groups'][0]['questions']
  self.assertEqual([o['count'] for o in qs[0]['options']],[0,10,10,0])
  self.assertEqual([o['count'] for o in qs[2]['options']],[10,0,0,10])
 def test_same_response_repeated_in_two_sources_preserves_provenance_but_counts_once(self):
  a=synthetic();b=deepcopy(a);b['id']='second'
  p,private=normalize_sources([a,b],'2026-12-28');self.assertEqual(p['coverage']['responses'],10);self.assertEqual(p['coverage']['duplicate_responses'],10)
  self.assertEqual(len(private),2);self.assertTrue(private[1]['responses'][0]['duplicate'])
 def test_auxiliary_roster_is_archived_not_counted_as_response(self):
  s=synthetic();s['sheets'].append({'sheet_name':'CIERRE','sheet_id':'2','rows':[{'row':1,'values':['Alumnos']},{'row':2,'values':['Synthetic roster']} ]})
  p,private=normalize_sources([s],'2026-12-28');self.assertEqual(p['coverage']['auxiliary_rows'],1);self.assertEqual(p['coverage']['responses'],10);self.assertEqual(len(private[0]['sheets']),2)
 def test_unknown_options_remain_explicit_and_missing_is_not_zero(self):
  s=synthetic();s['sheets'][0]['rows'][1]['values'][3]='Unknown option';s['sheets'][0]['rows'][2]['values'][3]=''
  p,_=normalize_sources([s],'2026-12-28');q=p['groups'][0]['questions'][0];self.assertEqual((q['unmapped'],q['missing']),(1,1));self.assertEqual(q['options'][1]['count'],8)
 def test_extra_public_fields_and_labels_are_rejected(self):
  for mutation in ['email','label','count','date']:
   d=deepcopy(PUBLIC)
   if mutation=='email':d['email']='x@example.invalid'
   if mutation=='label':d['groups'][0]['questions'][0]['options'][0]['label']='Raw private label'
   if mutation=='count':d['groups'][0]['questions'][0]['options'][0]['count']=1000
   if mutation=='date':d['coverage']['last_response_on']='2099-01-01'
   with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_surveys(d)
 def test_date_and_duplicate_source_fail_before_import(self):
  with self.assertRaises(ValueError):normalize_sources([synthetic(year=2030)],'2026-12-28')
  with self.assertRaises(ValueError):normalize_sources([synthetic(),synthetic()],'2026-12-28')
 def test_survey_endpoint_reads_only_published_table_and_fails_closed(self):
  class Connection:
   def __enter__(self):return self
   def __exit__(self,*a):return False
   def execute(self,q):
    if q!='SELECT document FROM published.surveys WHERE id=1':raise AssertionError('Private access attempted')
    return self
   def fetchone(self):return (PUBLIC,)
  main.survey_cache.update(value=None,until=0);main.rate.clear()
  with patch.object(main,'dataset',return_value={}),patch.object(main,'connect',return_value=Connection()),TestClient(main.app) as c:
   self.assertEqual(c.get('/api/surveys').json(),PUBLIC);self.assertEqual(c.post('/api/surveys',json={}).status_code,405)
   main.survey_cache.update(value=None,until=0)
   with patch.object(main,'connect',side_effect=RuntimeError('private error')):
    r=c.get('/api/surveys');self.assertEqual(r.status_code,503);self.assertNotIn('private error',r.text)
