"""One-off, transactional survey import. No public HTTP write path."""
from pathlib import Path
import argparse,json,sys
sys.path.insert(0,'/app')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from surveys import normalize_sources,digest
import psycopg
DDL='''
CREATE TABLE IF NOT EXISTS archive.survey_batches(id text PRIMARY KEY, imported_at timestamptz NOT NULL DEFAULT now(), captured_on date NOT NULL);
CREATE TABLE IF NOT EXISTS archive.survey_sources(batch_id text REFERENCES archive.survey_batches, source_id text, title text NOT NULL, sha256 text NOT NULL, document jsonb NOT NULL, PRIMARY KEY(batch_id,source_id));
CREATE TABLE IF NOT EXISTS archive.survey_questions(batch_id text, source_id text, sheet text, column_no integer, prompt text NOT NULL, PRIMARY KEY(batch_id,source_id,sheet,column_no), FOREIGN KEY(batch_id,source_id) REFERENCES archive.survey_sources);
CREATE TABLE IF NOT EXISTS archive.survey_responses(batch_id text, source_id text, sheet text, row_no integer, submitted_on date NOT NULL, kind text NOT NULL CHECK(kind IN ('presentation','closing','redhat')), instrument text NOT NULL, fingerprint text NOT NULL, duplicate boolean NOT NULL, PRIMARY KEY(batch_id,source_id,sheet,row_no), FOREIGN KEY(batch_id,source_id) REFERENCES archive.survey_sources);
CREATE TABLE IF NOT EXISTS archive.survey_answers(batch_id text, source_id text, sheet text, row_no integer, column_no integer, answer text NOT NULL, PRIMARY KEY(batch_id,source_id,sheet,row_no,column_no), FOREIGN KEY(batch_id,source_id,sheet,row_no) REFERENCES archive.survey_responses, FOREIGN KEY(batch_id,source_id,sheet,column_no) REFERENCES archive.survey_questions);
CREATE TABLE IF NOT EXISTS archive.survey_publication(id integer PRIMARY KEY CHECK(id=1), batch_id text NOT NULL REFERENCES archive.survey_batches);
CREATE TABLE IF NOT EXISTS published.surveys(id integer PRIMARY KEY CHECK(id=1), updated_at timestamptz NOT NULL DEFAULT now(), document jsonb NOT NULL);
REVOKE ALL ON archive.survey_batches,archive.survey_sources,archive.survey_questions,archive.survey_responses,archive.survey_answers,archive.survey_publication FROM PUBLIC,istea_reader;
REVOKE ALL ON published.surveys FROM PUBLIC;
GRANT SELECT ON published.surveys TO istea_reader;
'''
def import_document(conn,sources,captured_on):
 public,records=normalize_sources(sources,captured_on);batch=digest(sources)
 with conn.transaction():
  conn.execute("SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='30s';")
  conn.execute('SELECT pg_advisory_xact_lock(184271,5)')
  conn.execute(DDL)
  inserted=conn.execute('INSERT INTO archive.survey_batches(id,captured_on) VALUES(%s,%s) ON CONFLICT DO NOTHING RETURNING id',(batch,captured_on)).fetchone()
  if inserted:
   for source in records:
    conn.execute('INSERT INTO archive.survey_sources VALUES(%s,%s,%s,%s,%s::jsonb)',(batch,source['id'],source['title'],source['sha256'],json.dumps(source['sheets'],ensure_ascii=False)))
    for sheet in source['sheets']:
     if not sheet['rows'] or sheet['rows'][0]['values'][0]!='Marca temporal':continue
     for col,prompt in enumerate(sheet['rows'][0]['values']):
      if prompt.strip():conn.execute('INSERT INTO archive.survey_questions VALUES(%s,%s,%s,%s,%s)',(batch,source['id'],sheet['sheet_name'],col,prompt))
    for row in source['responses']:
     conn.execute('INSERT INTO archive.survey_responses VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',(batch,source['id'],row['sheet'],row['row'],row['submitted_on'],row['kind'],row['instrument'],row['fingerprint'],row['duplicate']))
     for col,prompt in enumerate(row['headers']):
      if prompt.strip():conn.execute('INSERT INTO archive.survey_answers VALUES(%s,%s,%s,%s,%s,%s)',(batch,source['id'],row['sheet'],row['row'],col,str(row['values'][col]) if len(row['values'])>col else ''))
  count=conn.execute('SELECT count(*) FROM archive.survey_responses WHERE batch_id=%s',(batch,)).fetchone()[0]
  if count!=public['coverage']['raw_responses']:raise ValueError('Private import does not reconcile')
  conn.execute('INSERT INTO archive.survey_publication VALUES(1,%s) ON CONFLICT(id) DO UPDATE SET batch_id=excluded.batch_id',(batch,))
  conn.execute('INSERT INTO published.surveys(id,document) VALUES(1,%s::jsonb) ON CONFLICT(id) DO UPDATE SET document=excluded.document,updated_at=now()',(json.dumps(public,ensure_ascii=False),))
 return {'status':'passed','batch':batch,'idempotent':not bool(inserted),'responses':count,'public_sha256':digest(public)}
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('input');parser.add_argument('--captured-on',required=True);parser.add_argument('--rehearse-rollback',action='store_true');args=parser.parse_args()
 sources=json.loads(Path(args.input).read_text());normalize_sources(sources,args.captured_on) # Validate before accessing credentials/database.
 password=Path('/run/secrets/owner_password').read_text().strip()
 with psycopg.connect(host='db',dbname='istea',user='istea_owner',password=password,connect_timeout=5) as conn:
  with conn.transaction(force_rollback=args.rehearse_rollback):
   result=import_document(conn,sources,args.captured_on)
  result['rollback_rehearsal']=args.rehearse_rollback
 print(json.dumps(result))
