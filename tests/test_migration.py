from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from scripts.migrate_public_snapshot import digest,migrate,write_backup

DOCUMENT=json.loads((Path(__file__).resolve().parents[1]/'data/public-snapshot.json').read_text())


class Connection:
    def __init__(self):
        self.document={**deepcopy(DOCUMENT),'schema_version':1}
        self.archive_count=1;self.queries=[];self.change_archive=False
    @contextmanager
    def transaction(self):
        previous=deepcopy(self.document)
        try:yield
        except Exception:self.document=previous;raise
    def execute(self,query,params=None):
        self.queries.append(query)
        if query.startswith('SELECT document'):self.row=(deepcopy(self.document),)
        elif query=='SELECT count(*) FROM archive.snapshots':self.row=(self.archive_count,)
        elif query.startswith('UPDATE published.dashboard'):
            self.document=json.loads(params[0])
            if self.change_archive:self.archive_count+=1
        else:raise AssertionError('Unexpected database mutation')
        return self
    def fetchone(self):return self.row


class MigrationTests(unittest.TestCase):
    def test_migration_saves_previous_and_only_changes_public_document(self):
        connection=Connection();saved=[];previous=deepcopy(connection.document)
        receipt=migrate(connection,DOCUMENT,digest(previous),saved.append)
        self.assertEqual(saved,[previous]);self.assertEqual(connection.document,DOCUMENT)
        self.assertEqual(receipt['archive_snapshots_preserved'],1)
        self.assertEqual([q for q in connection.queries if q.startswith('UPDATE')],
                         ['UPDATE published.dashboard SET document=%s::jsonb, updated_at=now() WHERE id=1'])

    def test_wrong_expected_document_blocks_all_writes(self):
        connection=Connection();saved=[]
        with self.assertRaises(ValueError):migrate(connection,DOCUMENT,'0'*64,saved.append)
        self.assertEqual(saved,[]);self.assertEqual(connection.document['schema_version'],1)

    def test_invalid_new_document_never_accesses_database(self):
        connection=Connection();invalid=deepcopy(DOCUMENT);invalid['schema_version']=1
        with self.assertRaises(ValueError):migrate(connection,invalid,digest(connection.document),lambda _:None)
        self.assertEqual(connection.queries,[])

    def test_archive_change_aborts_transaction(self):
        connection=Connection();connection.change_archive=True;previous=deepcopy(connection.document)
        with self.assertRaises(ValueError):migrate(connection,DOCUMENT,digest(previous),lambda _:None)
        self.assertEqual(connection.document,previous)

    def test_backup_is_private_and_never_overwrites_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'previous.json';write_backup(path,DOCUMENT)
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError):write_backup(path,DOCUMENT)


if __name__=='__main__':unittest.main()
