"""Build/check public docs and QA from the versioned snapshot, without credentials."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.public_data import validate_public


def outputs():
    document = json.loads((ROOT/'data/public-snapshot.json').read_text())
    report = validate_public(document)
    return {
        'data/quality-report.json': json.dumps(report, ensure_ascii=False, indent=2)+'\n',
        'app/static/data-dictionary.md': (ROOT/'docs/DICCIONARIO-DATOS.md').read_text(),
        'app/static/data-changelog.md': (ROOT/'docs/CAMBIOS-DATOS.md').read_text(),
        'proposal/assets/data.js': 'window.ISTEA_SNAPSHOT = '+json.dumps(document, ensure_ascii=False)+';\n',
    }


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
