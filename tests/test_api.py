"""Exercise the actual HTTP app with a fake public DB, no real credentials."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main
from app.public_data import validate_public

DOCUMENT = json.loads((Path(__file__).resolve().parents[1]/'data/public-snapshot.json').read_text())


class PublicConnection:
    def __init__(self, document): self.document = document
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def execute(self, query):
        if query not in ('SELECT document FROM published.dashboard WHERE id=1', 'SELECT 1', 'SELECT document FROM published.surveys WHERE id=1'):
            raise AssertionError('Unexpected database access')
        return self
    def fetchone(self): return (self.document,)



class ApiTests(unittest.TestCase):
    def setUp(self):
        main.cache.update(value=None, until=0)
        main.rate.clear()
        main.survey_cache.update(value=None,until=0)

    def test_quality_and_stats_describe_same_document(self):
        with patch.object(main, 'connect', return_value=PublicConnection(DOCUMENT)), TestClient(main.app) as client:
            stats = client.get('/api/stats')
            self.assertEqual(stats.status_code, 200)
            self.assertEqual(client.get('/api/data-quality').json(), validate_public(stats.json()))
            for path in ['/', '/api/stats', '/api/data-quality', '/assets/data.mjs',
                         '/assets/release.json', '/assets/data-dictionary.md', '/assets/data-changelog.md']:
                r = client.get(path)
                self.assertEqual(r.status_code, 200, path)
                self.assertEqual(r.headers['x-content-type-options'], 'nosniff')
                self.assertIn("script-src 'self'", r.headers['content-security-policy'])
            self.assertEqual(client.get('/assets/private.json').status_code, 404)
            self.assertEqual(client.post('/api/stats', json={}).status_code, 405)

    def test_incompatible_dataset_blocks_startup(self):
        d = deepcopy(DOCUMENT); d['schema_version'] = 2
        with patch.object(main, 'connect', return_value=PublicConnection(d)), self.assertRaises(ValueError):
            with TestClient(main.app): pass

    def test_unavailable_db_does_not_serve_old_values_after_cache_expiry(self):
        with patch.object(main, 'connect', return_value=PublicConnection(DOCUMENT)), TestClient(main.app) as client:
            main.cache.update(value=DOCUMENT, until=0)
            with patch.object(main, 'connect', side_effect=RuntimeError('synthetic private detail')):
                r = client.get('/api/stats')
                self.assertEqual(r.status_code, 503)
                self.assertNotIn('synthetic private detail', r.text)


if __name__ == '__main__': unittest.main()
