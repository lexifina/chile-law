"""Add the constitutional reform laws the Constitution names as standalone acts (ley-NNNNN/), today's text of each.

Run from the repository root, with standard-library Python 3.10 or later:

    python -X utf8 tools/constitution/reforms.py --src DIR             # fetch, check, write the files
    python -X utf8 tools/constitution/reforms.py --src DIR --commit    # ... and commit them on HEAD, one per law

Why: the Constitution's transitional provisions name the reform laws in LAWS; their changes are held as versions of
constitucion/, but the laws themselves (with their own transitional articles) were not held.

What it does, for each law in LAWS, in in-force order (the same steps as tools/constitution/dfl1791.py):

1. Fetches the law's current text as LeyChile serves it to its reader, as JSON (by idLey), into DIR.
2. Writes the act in this repository's layout (as tools/build.py writes an act): encabezado.md, one file per
   article (art-001.md, art-034-a.md, art-transitorio-001.md ...), promulgacion.md, titulos.md (the Título and
   Capítulo headings); one line per paragraph, without LeyChile's margin notes and NOTA notes; and README.md.
3. Checks that every file's letters and digits equal its part of the page with the notes removed, and that every
   article of the act's structure has its file.
4. --commit: one commit, authored by the act at an address that cannot exist, dated noon in Santiago on the day the
   current version took effect (LeyChile's `vigencias`), with In-force / Source / Kind trailers; committer Lexifina,
   dated now, never earlier than HEAD's committer date. Earlier versions are not added.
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
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
LAWS = ['20050', '21200', '21248', '21254', '21295', '21385']
COMMITTER = ('Lexifina', 'chile-law@lexifina.com')


def lines(frag: str) -> list:
    frag = re.sub(r'<span class="n"[^>]*>.*?</span>', '', frag, flags=re.S)
    frag = re.sub(r'<div class="n rnp"[^>]*>.*?</div>', '', frag, flags=re.S)
    frag = re.sub(r'<div class="np"[^>]*>.*?</div>', '', frag, flags=re.S)
    out = []
    for p in re.split(r'</div>|<div[^>]*>|<br\s*/?>', frag):
        s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', p)).replace('\xa0', ' ')).strip()
        if s:
            out.append(s)
    return out


def art_name(n: str, trans: bool, within: str = '') -> str:
    if re.match(r'(?i)art[ií]culo\s+[uú]nico$', n.strip()):
        return 'art-unico.md'
    m = re.match(r'(?i)art[ií]culo\s+(\d+)\s*(.*)$', n.strip())
    if not m:
        sys.exit(f'article name not read: {n}')
    suf = re.sub(r'[^a-z0-9]+', '-', m.group(2).strip().lower()).strip('-')
    return (f'art-{"transitorio-" if trans else ""}{int(m.group(1)):03d}' + (f'-{suf}' if suf else '')
            + (f'-del-{within}' if within else '') + '.md')


def keep(s: str) -> str:
    return re.sub(r'[\W_]', '', s)


def git(*a, env=None):
    return subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, check=True, env=env).stdout


def build(a, ley: str) -> tuple:
    dotted = f'{int(ley):,}'.replace(',', '.')
    PAGE = f'https://www.bcn.cl/leychile/navegar?idLey={ley}'
    JSON_URL = f'https://nuevo.leychile.cl/servicios/Navegar/get_norma_json?idLey={ley}'
    DIR = f'ley-{ley}'
    AUTHOR = (f'Ley {dotted}', f'ley-{ley}@leychile.invalid')
    f = a.src / f'ley-{ley}.json'
    if not f.exists():
        req = urllib.request.Request(JSON_URL, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=120) as r:
            f.write_bytes(r.read())
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    d = json.loads(raw)
    meta = d['metadatos']
    day = max(v['desde'] for v in meta['vigencias'])  # the newest version's first day
    struct = {}

    def walk_s(nodes, trans, within):
        for x in nodes:
            t = trans or x['n'].strip().lower().startswith('artículos transitorios')
            w = within
            if x.get('t') == 13:  # "Doble Articulado del Artículo ÚNICO": the articles the single article enacts
                w = 'art-' + re.sub(r'(?i)^.*art[ií]culo\s+', '', x['n'].strip()).lower().replace('ú', 'u')
            struct[x['i']] = (x['n'].strip(), x.get('t'), t, w)
            walk_s(x.get('h', []), t, w)
    walk_s(d['estructura'], False, '')
    files, titulos, checks = {}, [], 0

    def walk(nodes):
        nonlocal checks
        for x in nodes:
            n, kind, trans, within = struct[x['i']]
            body = lines(x.get('t', ''))
            if n == 'Encabezado' or n.startswith('Encabezado'):
                name = 'encabezado.md'
            elif n.startswith('Promulgaci'):
                name = 'promulgacion.md'
            elif kind == 6:
                name = art_name(n, trans, within)
            elif n.startswith('Anexo'):
                name = 'anexo.md'
            else:
                if kind != 13:
                    titulos.append(n)
                name = None
            if name:
                if name in files:
                    sys.exit(f'two parts named {name}')
                files[name] = '\n'.join(body) + '\n'
                if keep(files[name]) == keep(' '.join(body)) and keep(files[name]):
                    checks += 1
            walk(x.get('h', []))
    walk(d['html'])
    if titulos:
        files['titulos.md'] = '\n'.join(titulos) + '\n'
    arts = sum(1 for v in struct.values() if v[1] == 6)
    print(f'{DIR}: {checks}/{len(files) - bool(titulos)} parts equal the page without its notes; {arts} articles in the structure, '
          f'{sum(1 for k in files if k.startswith("art-"))} article files; current version in force from {day}')
    if checks != len(files) - bool(titulos) or arts != sum(1 for k in files if k.startswith('art-')):
        sys.exit(1)
    if (ROOT / DIR).exists() or git('ls-tree', '--name-only', 'HEAD', DIR).strip():
        sys.exit(f'{DIR} already held')
    out = ROOT / DIR
    out.mkdir(exist_ok=True)
    for k, v in files.items():
        (out / k).write_text(v, encoding='utf-8', newline='\n')
    title = meta['titulo_norma'].strip()
    (out / 'README.md').write_text(
        f'# Ley {dotted}, {title.capitalize()}\n\n'
        f'Ley {dotted}, promulgated {meta["fecha_promulgacion"]}, published in the Diario Oficial '
        f'{meta["fecha_publicacion"]}; today\'s text, in force from {day} · <{PAGE}>\n\n'
        'A constitutional reform law named by the Constitution\'s transitional provisions; its amendments are held as '
        'versions of constitucion/. Only the law\'s current text is held here.\n\n'
        f'Source: LeyChile (Biblioteca del Congreso Nacional), {JSON_URL} (sha256 `{sha}`), retrieved '
        f'{dt.date.today().isoformat()}; see tools/constitution/reforms.py.\n', encoding='utf-8', newline='\n')
    return day, DIR, AUTHOR, title, arts, meta, PAGE


def commit(day, DIR, AUTHOR, title, arts, meta, PAGE, first):
    if True:
        noon = dt.datetime.fromisoformat(day + 'T12:00:00').replace(tzinfo=ZoneInfo('America/Santiago'))
        floor = int(git('log', '-1', '--format=%ct', 'HEAD').strip())
        now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), floor)
        env = dict(os.environ, GIT_AUTHOR_NAME=AUTHOR[0], GIT_AUTHOR_EMAIL=AUTHOR[1], GIT_AUTHOR_DATE=noon.isoformat(),
                   GIT_COMMITTER_NAME=COMMITTER[0], GIT_COMMITTER_EMAIL=COMMITTER[1], GIT_COMMITTER_DATE=f'{now} +0000')
        git('add', '--sparse', DIR, *(['tools/constitution/reforms.py'] if first else []))
        msg = (f'{AUTHOR[0]}: {arts} articles, today\'s text\n\n{title}\n\n'
               'A constitutional reform law named by the Constitution\'s transitional provisions.\n\n'
               f'Law: {AUTHOR[0]}\nKind: law\nPublished: {meta["fecha_publicacion"]}\nIn-force: {day}\nSource: {PAGE}\n')
        git('-c', f'user.name={COMMITTER[0]}', '-c', f'user.email={COMMITTER[1]}', 'commit', '-q', '-m', msg, env=env)
        print(git('log', '-1', '--format=%H').strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True, type=Path)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    a.src.mkdir(parents=True, exist_ok=True)
    built = sorted((build(a, ley) for ley in LAWS), key=lambda b: b[0])
    if a.commit:
        for k, b in enumerate(built):
            commit(*b, first=k == 0)


if __name__ == '__main__':
    main()
