"""Local browser-test fixture: real HTTP app, public snapshot, fake DB only."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'tests'))
import uvicorn
from app import main
from test_api import PublicConnection

document = json.loads((ROOT/'data/public-snapshot.json').read_text())
main.connect = lambda: PublicConnection(document)
if __name__ == '__main__':
    uvicorn.run(main.app, host='127.0.0.1', port=int(sys.argv[1]), log_level='warning', access_log=False)
