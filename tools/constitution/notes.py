"""Write constitucion/notes.json: LeyChile's notes on each provision of the Constitution.

Run from the repository root, with standard-library Python 3.10 or later:

    python -X utf8 tools/constitution/notes.py --src DIR             # fetch, check, write the file
    python -X utf8 tools/constitution/notes.py --src DIR --commit    # ... and commit it on HEAD

What it does:

1. Fetches the current text of the Constitution (Decreto 100 de 2005, idNorma 242302) as LeyChile (Biblioteca del
   Congreso Nacional) serves it to its own reader, as JSON (JSON_URL), into DIR (unless already there).
2. For each provision in the text's structure (Artículo, disposición transitoria, ...) takes, word for word with tags
   removed and line breaks as spaces:
   - the modification notes LeyChile prints in the margin (`<span class="n">`): the source of each passage, e.g.
     "LEY N° 19.611 Art. único Nº1 D.O. 16.06.1999" ("kind": "modification");
   - its editorial notes (`<div class="np">`, headed NOTA), e.g. "Véase el Auto Acordado ..." ("kind": "nota").
3. Checks that every note is in the page's text (whitespace normalised) and counts them.
4. Writes constitucion/notes.json ({"status": [], "notes": [{"provision", "kind", "note", "source"}]}) and one line
   about it in constitucion/README.md.
5. --commit: one commit on HEAD, `Kind: documentation`, authored by the publisher, dated noon in Santiago on the
   retrieval day; committer Lexifina, dated now, never earlier than HEAD's committer date.
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ID = 242302
PAGE = f'https://www.bcn.cl/leychile/navegar?idNorma={ID}'
JSON_URL = f'https://nuevo.leychile.cl/servicios/Navegar/get_norma_json?idNorma={ID}'
COMMITTER = ('Lexifina', 'chile-law@lexifina.com')
AUTHOR = ('Biblioteca del Congreso Nacional (LeyChile)', 'leychile@bcn.invalid')
LINE = ('`notes.json` holds the notes LeyChile prints on each provision of today\'s text (the law and Diario Oficial '
        'date behind each passage, and its NOTA notes); see tools/constitution/notes.py.')


def text(frag: str) -> str:
    frag = re.sub(r'<br\s*/?>', ' ', frag)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', frag)).replace('\xa0', ' ')).strip()


def git(*a, env=None):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, check=True, env=env).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, type=Path)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    a.src.mkdir(parents=True, exist_ok=True)
    f = a.src / f'norma-{ID}.json'
    if not f.exists():
        req = urllib.request.Request(JSON_URL, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r:
            f.write_bytes(r.read())
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    d = json.loads(raw)
    names = {}

    def walk_s(nodes, path):
        for x in nodes:
            names[x['i']] = x['n'].strip()
            walk_s(x.get('h', []), path + [x['n']])
    walk_s(d['estructura'], [])
    notes, whole = [], []

    def walk(nodes):
        for x in nodes:
            t = x.get('t', '')
            whole.append(text(t))
            prov = names.get(x.get('i'), '')
            for m in re.finditer(r'<span class="n"[^>]*>(.*?)</span>', t, re.S):
                notes.append({'provision': prov, 'kind': 'modification', 'note': text(m.group(1)), 'source': PAGE})
            for m in re.finditer(r'<div class="np"[^>]*>(.*?)</div>', t, re.S):
                body = re.sub(r'^\s*<a [^>]*>NOTA</a>', '', m.group(1).strip())
                notes.append({'provision': prov, 'kind': 'nota', 'note': text(body), 'source': PAGE})
            walk(x.get('h', []))
    walk(d['html'])
    page = ' '.join(whole)
    ok = sum(1 for n in notes if n['note'] and n['note'] in page)
    missing = [n for n in notes if not n['provision']]
    mods = sum(1 for n in notes if n['kind'] == 'modification')
    print(f'{ok}/{len(notes)} notes found in the page text ({mods} modification notes, {len(notes) - mods} NOTA); '
          f'{len(missing)} without a provision name')
    if ok != len(notes) or missing:
        sys.exit(1)
    (ROOT / 'constitucion' / 'notes.json').write_text(
        json.dumps({'status': [], 'notes': notes, 'retrieved': dt.date.today().isoformat(),
                    'source_sha256': sha, 'source_json': JSON_URL}, ensure_ascii=False, indent=1) + '\n',
        encoding='utf-8', newline='\n')
    readme = ROOT / 'constitucion' / 'README.md'
    r = readme.read_text(encoding='utf-8')
    if LINE not in r:
        readme.write_text(r.rstrip('\n') + '\n\n' + LINE + '\n', encoding='utf-8', newline='\n')
    if a.commit:
        day = dt.date.today().isoformat()
        floor = int(git('log', '-1', '--format=%ct', 'HEAD').strip())
        now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), floor)
        env = dict(os.environ, GIT_AUTHOR_NAME=AUTHOR[0], GIT_AUTHOR_EMAIL=AUTHOR[1],
                   GIT_AUTHOR_DATE=f'{day}T12:00:00-03:00', GIT_COMMITTER_NAME=COMMITTER[0],
                   GIT_COMMITTER_EMAIL=COMMITTER[1], GIT_COMMITTER_DATE=f'{now} +0000')
        git('add', '--sparse', 'constitucion/notes.json', 'constitucion/README.md', 'tools/constitution/notes.py')
        msg = ('Constitución: notes.json, LeyChile\'s notes on each provision\n\n'
               f'{mods} modification notes (the law and D.O. date behind each passage) and {len(notes) - mods} NOTA '
               'notes, as LeyChile prints them on today\'s text.\n\n'
               f'In-force: {day}\nSource: {PAGE}\nKind: documentation\n')
        git('-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit', '-q', '-m', msg, env=env)
        print(git('log', '-1', '--format=%H').strip())


if __name__ == '__main__':
    main()
