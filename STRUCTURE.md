# Structure

The national law of Chile: one folder per norm, inside a folder for its kind of norm, named as LeyChile (Biblioteca del
Congreso Nacional) names the kinds. The Código del Trabajo is `codigos/codigo-trabajo/`, Ley 19.628 is
`leyes/ley-19628/`, Decreto Ley 3.500 is `decretos-leyes/dl-3500/`.

## Top-level folders

- `codigos/`: the codes (14), one folder each: `codigos/codigo-civil/`, `codigos/codigo-penal/`,
  `codigos/codigo-trabajo/`, `codigos/codigo-procedimiento-penal/` ...
- `leyes/`: the Leyes, one folder each named `ley-<number without dots>` (324): `leyes/ley-19628/`, `leyes/ley-21385/`.
- `decretos-leyes/`: the decretos leyes, `dl-<number>` (30): `decretos-leyes/dl-3500/`, `decretos-leyes/dl-824/`.
- `decretos-con-fuerza-de-ley/`: the decretos con fuerza de ley, `dfl-<number>[-<year>][-<ministry>]` (15):
  `decretos-con-fuerza-de-ley/dfl-458/`, `decretos-con-fuerza-de-ley/dfl-1-2005-salud/`.
- `otras/`: the five norms whose kind the repository's data does not record (it gives only their names):
  `otras/ley-concesiones-obras-publicas/`, `otras/ley-general-bancos/`, `otras/ley-general-cooperativas/`,
  `otras/ley-general-servicios-electricos/`, `otras/ordenanza-aduanas/`.
- `constitucion/`: the Constitution of 1980 as amended, with `notes.json` (LeyChile's notes on each provision).
- `data/`: the tables the tools and global-law read: `versions.json` (every act and the day each version took effect),
  `laws.csv`, `commits.csv`, `paths.json` (each act id and its folder), `repo.json`, and the README charts.
- `tools/`: the build, append, check and reading scripts (`on.py` and `en_vigor_el.py` read a norm on a given day).
- `vulnerabilities/` and `visualisations/`: each holds only a README so far.

`data/paths.json` maps every act id (the folder's own name, which `tools/on.py`, `tools/en_vigor_el.py` and
`data/versions.json` use) to its folder: `codigo-trabajo` -> `codigos/codigo-trabajo`.

## Inside a norm's folder

- `README.md`: the norm's provisions and when each changed.
- `art-001.md`, `art-0102.md`, `art-058-bis.md`, ...: one file per article, numbered as the norm numbers them.
- `disp-transitoria-001.md` or `art-transitorio-001.md`: transitory provisions.
- `encabezado.md`, `titulos.md`, `promulgacion.md`, `anexo.md`: the heading, the titles, the promulgation formula and
  annexes, where the norm has them.

## The move of 2026-12-17

Until 2026-12-17 every norm's folder was at the top of the repository (`codigo-trabajo/`, `ley-19628/`, `dl-3500/`).
The commit `Layout: codes, Leyes, decretos leyes and DFL in folders by kind` moved them into the kind folders, file for
file, with no change to any text, and added `data/paths.json`; commits before it, and the `futuro` branch, hold the old
paths. `git log --follow codigos/codigo-trabajo/art-067.md` follows a file across the move, and `tools/on.py` and
`tools/en_vigor_el.py` take an act id and read either layout.

## How commits are dated

Each commit is the day a change took effect, at noon in Santiago, with the `In-force:` trailer giving the day exactly;
see `README.md`. Read one norm with `python tools/en_vigor_el.py <date> <act id> [article]`, or with
`git log -- codigos/codigo-trabajo codigo-trabajo` (both paths, for the commits before the move).
