"""Build/check public docs and QA from the versioned snapshot, without credentials."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.public_data import validate_public
from app.surveys import validate_surveys


def outputs():
    document = json.loads((ROOT/'data/public-snapshot.json').read_text())
    report = validate_public(document)
    surveys=json.loads((ROOT/'data/survey-snapshot.json').read_text());survey_report=validate_surveys(surveys)
    html=(ROOT/'app/static/index.html').read_text()
    demo=html.replace('href="/assets/', 'href="assets/').replace('src="/assets/', 'src="assets/')
    demo=demo.replace('content="/api/surveys"','content="assets/surveys.json"')
    demo=demo.replace('content="/api/stats"','content="assets/snapshot.json"')
    demo=demo.replace('href="/api/stats"','href="assets/snapshot.json"')
    demo=demo.replace('href="/api/data-quality"','href="assets/quality-report.json"')
    result = {
        'data/survey-quality-report.json':json.dumps(survey_report,ensure_ascii=False,indent=2)+'\n',
        'proposal/assets/surveys.json':json.dumps(surveys,ensure_ascii=False,indent=2)+'\n',
        'data/quality-report.json': json.dumps(report, ensure_ascii=False, indent=2)+'\n',
        'app/static/data-dictionary.md': (ROOT/'docs/DICCIONARIO-DATOS.md').read_text(),
        'app/static/data-changelog.md': (ROOT/'docs/CAMBIOS-DATOS.md').read_text(),
        'proposal/index.html': demo,
        'proposal/assets/snapshot.json': json.dumps(document,ensure_ascii=False,indent=2)+'\n',
        'proposal/assets/quality-report.json': json.dumps(report,ensure_ascii=False,indent=2)+'\n',
    }
    for name in ['app.js','data.mjs','surveys.mjs','style.css','release.json']:
        result['proposal/assets/'+name]=(ROOT/'app/static'/name).read_text()
    result['proposal/assets/data-dictionary.md']=result['app/static/data-dictionary.md']
    result['proposal/assets/data-changelog.md']=result['app/static/data-changelog.md']
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    stale = []
    for name, content in outputs().items():
        path = ROOT/name
        if args.check:
            if not path.exists() or path.read_text() != content:
                stale.append(name)
        else:
            path.write_text(content)
    if stale:
        raise SystemExit('Regenerate public artifacts: '+', '.join(stale))
    print('Public artifacts verified.' if args.check else 'Public artifacts generated.')
