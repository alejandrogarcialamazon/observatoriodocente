"""Execute inside app container; only print non-sensitive test outcomes."""
import os,urllib.request,urllib.error
import main
assert os.getuid()==10001
assert not os.path.exists('/run/secrets/owner_password')
with main.connect() as c:
    row=c.execute("SELECT has_schema_privilege(current_user,'archive','USAGE'), has_table_privilege(current_user,'published.dashboard','SELECT'), has_table_privilege(current_user,'published.dashboard','UPDATE')").fetchone()
    assert row==(False,True,False),row
try:
    with main.connect() as c:c.execute('SELECT document FROM archive.snapshots LIMIT 1')
except main.psycopg.errors.InsufficientPrivilege:pass
else:raise AssertionError('Acceso privado permitido')
try:
    with open('/app/write-probe','w') as f:f.write('test')
except OSError:pass
else:raise AssertionError('Rootfs escribible')
status=[]
for i in range(181):
    req=urllib.request.Request('http://127.0.0.1:8000/api/stats',headers={'X-Forwarded-For':'198.51.100.123'})
    try:
        with urllib.request.urlopen(req,timeout=5) as r:status.append(r.status)
    except urllib.error.HTTPError as e:status.append(e.code)
assert status[0]==200 and status[-1]==429,status[-3:]
print('PASS: UID sin root; sin secreto administrativo; esquema privado denegado; SELECT público permitido; UPDATE denegado; rootfs solo lectura; límite HTTP 429')
