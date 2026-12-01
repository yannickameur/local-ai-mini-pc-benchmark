"""Import only named benchmark sources from Jarvis; never run them.
Review the imported files before publishing. No raw home directory is copied.
"""
import argparse
import pathlib
import re

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=pathlib.Path)
args = parser.parse_args()
root = pathlib.Path(__file__).resolve().parents[1]
# These are the only missing original scripts; public V2/V3 are already adapted.
names = ('run.py', 'toolcalling.py', 'agentic.py', 'bugfix-prompt.txt')
secret = re.compile(r'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|Bearer\s+[A-Za-z0-9._~-]{20,}|(?:api[_-]?key|password|access[_-]?token|secret)\s*[:=]\s*[\"\'][A-Za-z0-9._~+/-]{12,}[\"\']', re.I)
prepared = {}
for name in names:
    src = args.source / name
    if not src.is_file() or src.is_symlink():
        raise SystemExit(f'Missing or non-regular source: {name}')
    body = src.read_text(encoding='utf-8')
    if secret.search(body):
        raise SystemExit(f'Potential secret in {name}; inspect manually. No sources imported.')
    body = body.replace('192.168.1.99', '127.0.0.1').replace('/home/jarvis', '/home/benchmark').replace('jarvis-server', 'benchmark-server')
    prepared[name] = body
for name, body in prepared.items():
    dest = root / 'scripts' / 'historical' / name if name.endswith('.py') else root / 'prompts' / 'bugfix-original.txt'
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.read_text(encoding='utf-8') != body:
        raise SystemExit(f'Existing file differs: {dest.relative_to(root)}; review before overwriting.')
    dest.write_text(body, encoding='utf-8')
    print(f'Imported: {dest.relative_to(root)}')
print('Review all files before git push. Pattern scanning does not guarantee absence of secrets.')
