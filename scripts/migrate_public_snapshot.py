"""One-off administrative migration. Never called by the public HTTP service."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'app'))
sys.path.insert(0, '/app')
from public_data import validate_public


def digest(document):
    return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def write_backup(path, document):
    if path.parent.is_symlink() or not path.parent.is_dir():
        raise ValueError('Unsafe rollback directory')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as output:
        json.dump(document,output,ensure_ascii=False,indent=2)
        output.write('\n');output.flush();os.fsync(output.fileno())


def migrate(connection, document, expected_sha256, save_previous):
    validate_public(document)
    if not re.fullmatch(r'[0-9a-f]{64}',expected_sha256):
        raise ValueError('Expected snapshot digest is required')
    with connection.transaction():
        row=connection.execute('SELECT document FROM published.dashboard WHERE id=1 FOR UPDATE').fetchone()
        if row is None or digest(row[0])!=expected_sha256:
            raise ValueError('Published snapshot changed; reconcile before migration')
        previous=row[0]
        archive_count=connection.execute('SELECT count(*) FROM archive.snapshots').fetchone()[0]
        save_previous(previous)
        connection.execute('UPDATE published.dashboard SET document=%s::jsonb, updated_at=now() WHERE id=1',
                           (json.dumps(document,ensure_ascii=False),))
        if connection.execute('SELECT count(*) FROM archive.snapshots').fetchone()[0]!=archive_count:
            raise ValueError('Archive changed during public migration')
    return {'status':'success','previous_sha256':expected_sha256,'current_sha256':digest(document),
            'dataset_version':document['dataset_version'],'courses':len(document['courses']),
            'enrollments':document['summary']['enrollments'],'archive_snapshots_preserved':archive_count}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,default=Path('/input/public-snapshot.json'))
    parser.add_argument('--expected-sha256',required=True)
    parser.add_argument('--rollback-file',type=Path,required=True)
    args=parser.parse_args()
    import psycopg
    document=json.loads(args.snapshot.read_text())
    password=Path('/run/secrets/owner_password').read_text().strip()
    with psycopg.connect(host='db',dbname='istea',user='istea_owner',password=password,
        connect_timeout=5,options='-c statement_timeout=5000 -c lock_timeout=5000') as connection:
        receipt=migrate(connection,document,args.expected_sha256,
                        lambda previous:write_backup(args.rollback_file,previous))
    print(json.dumps(receipt,ensure_ascii=False))


if __name__=='__main__':
    try:main()
    except Exception:
        print('Public snapshot migration failed; private diagnostics suppressed.',file=sys.stderr)
        raise SystemExit(1)
