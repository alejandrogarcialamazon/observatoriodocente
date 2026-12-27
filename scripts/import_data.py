"""Run as a one-off container; never import through the public HTTP service."""
from pathlib import Path
import sys, json, hashlib, os
sys.path.insert(0,'/app')
from normalize import build
import psycopg
root=Path('/input')
history=json.loads((root/'historial.json').read_text())
details=json.loads((root/'detalles.json').read_text())
public=build(history,details,dataset_version=os.environ['ISTEA_DATASET_VERSION'],
             expected_courses=int(os.environ['ISTEA_EXPECTED_COURSES']))
raw={'history':history,'details':details}
serialized=json.dumps(raw,ensure_ascii=False,sort_keys=True)
digest=hashlib.sha256(serialized.encode()).hexdigest()
password=Path('/run/secrets/owner_password').read_text().strip()
with psycopg.connect(host='db',dbname='istea',user='istea_owner',password=password) as c:
    c.execute('INSERT INTO archive.snapshots(sha256,document) VALUES(%s,%s::jsonb) ON CONFLICT(sha256) DO NOTHING',(digest,serialized))
    c.execute('INSERT INTO published.dashboard(id,document) VALUES(1,%s::jsonb) ON CONFLICT(id) DO UPDATE SET document=excluded.document,updated_at=now()', (json.dumps(public,ensure_ascii=False),))
print(json.dumps({'imported':len(public['courses']),'sha256':digest}))
