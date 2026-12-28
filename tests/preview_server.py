"""Local browser-test fixture: real HTTP app, public snapshot, fake DB only."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'tests'))
import uvicorn
from fastapi.staticfiles import StaticFiles
from app import main
from test_api import PublicConnection

document = json.loads((ROOT/'data/public-snapshot.json').read_text())
surveys = json.loads((ROOT/'data/survey-snapshot.json').read_text())
class PreviewConnection(PublicConnection):
    def execute(self,query):
        self.survey = query == 'SELECT document FROM published.surveys WHERE id=1'
        return super().execute(query)
    def fetchone(self):return (surveys if self.survey else self.document,)
main.connect = lambda: PreviewConnection(document)
main.app.mount('/demo',StaticFiles(directory=ROOT/'proposal',html=True),name='demo')
if __name__ == '__main__':
    uvicorn.run(main.app, host='127.0.0.1', port=int(sys.argv[1]), log_level='warning', access_log=False)
