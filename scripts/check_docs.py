"""Check repository-local Markdown links and accidental personal-path leaks."""
from pathlib import Path
import re
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
errors = []
count = 0
documents = list(ROOT.glob('*.md')) + [p for p in (ROOT / 'docs').rglob('*.md') if 'plans' not in p.parts]
for document in documents:
    content = document.read_text(encoding='utf-8')
    for match in re.finditer(r'!?\[[^\]]*\]\(([^)]+)\)', content):
        target = match.group(1).split('#', 1)[0]
        if not target or urllib.parse.urlparse(target).scheme:
            continue
        path = (document.parent / urllib.parse.unquote(target)).resolve()
        count += 1
        if not path.exists() or not path.is_relative_to(ROOT):
            errors.append(str(document.relative_to(ROOT)) + ': missing/outside link ' + target)
for folder in ['arcnotepadpp', 'tests', 'scripts']:
    for path in (ROOT / folder).glob('*.py'):
        content = path.read_text(encoding='utf-8')
        if re.search(r'/home/[A-Za-z0-9_.-]+/', content):
            errors.append(str(path.relative_to(ROOT)) + ': personal home path')
for error in errors:
    print(error, file=sys.stderr)
print(f'Checked {count} local Markdown links across {len(documents)} documents; {len(errors)} errors.')
raise SystemExit(bool(errors))
