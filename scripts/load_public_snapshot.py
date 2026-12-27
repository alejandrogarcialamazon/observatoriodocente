"""Initialize the public dashboard without including any original student data."""
from pathlib import Path
import json, sys
sys.path.insert(0,"/app")
from public_data import validate_public
import psycopg
document=json.loads(Path('/input/public-snapshot.json').read_text())
validate_public(document)
password=Path('/run/secrets/owner_password').read_text().strip()
with psycopg.connect(host='db',dbname='istea',user='istea_owner',password=password) as connection:
    connection.execute('INSERT INTO published.dashboard(id,document) VALUES(1,%s::jsonb) '
        'ON CONFLICT(id) DO UPDATE SET document=excluded.document,updated_at=now()',
        (json.dumps(document,ensure_ascii=False),))
print(json.dumps({'public_courses_loaded':len(document['courses']),'private_records_imported':False}))
