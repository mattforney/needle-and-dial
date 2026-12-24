#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The slur screens fail closed (audit S3, 2 Dec 2026): with their private term list missing, 6925's
research/numbers/curate.py, the Jukebox's research/jukebox/catalog.py and the library build's screened parts
(research/library/build.py gramophone and freeform, 5 Dec; its radio and Christmas parts have no list, Matt's call)
stop with an error that names --no-screen, before they write anything, and so does tools/screen.py, the check of every screened catalog, which also flags what a
list names without printing the word, and warns when the Jukebox's and the Gramophone's shared list differ. The troupe
rule is the same in the Jukebox's builder and in the check. (The lists stay outside the repository, so this runs
without them.)

  python3 tools/test_screens.py
"""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
for script, args, env, outs in [('research/numbers/curate.py', [], 'ND_SCREEN', ['catalog/numbers.json', 'research/numbers/curate.md', 'research/numbers/held.json']),
                                ('research/jukebox/catalog.py', [], 'ND_JUKEBOX_SCREEN', ['catalog/jukebox.json', 'research/jukebox/held.json']),
                                ('research/library/build.py', ['gramophone', 'freeform'], 'ND_LIBRARY_SCREEN', ['catalog/gramophone.json', 'research/gramophone/held.json', 'catalog/freeform.json', 'research/library/held.json'])]:
    before = {f: os.stat(os.path.join(ROOT, f)).st_mtime_ns for f in outs}
    r = subprocess.run([sys.executable, script, *args], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, env: os.path.join(ROOT, 'no-such-dir', 'terms.txt')}, timeout=600)
    if r.returncode == 0:
        fails.append(f'{script} ran without its screen list')
    elif '--no-screen' not in r.stderr:
        fails.append(f'{script} stopped without saying how to build unscreened: {r.stderr.strip()[-200:]}')
    touched = [f for f in outs if os.stat(os.path.join(ROOT, f)).st_mtime_ns != before[f]]
    if touched:
        fails.append(f'{script} wrote {", ".join(touched)} before stopping')

# The library build's radio and Christmas parts have no word list (Matt, 5 Dec 2026): it asks for one only for the
# parts that have one.
sys.path.insert(0, os.path.join(ROOT, 'research', 'library'))
import build  # noqa: E402
if build.SCREENED != {'gramophone', 'freeform', 'tapers'}:
    fails.append(f"research/library/build.py screens {sorted(build.SCREENED)}, not the Gramophone, Free Form and the Taper's Section alone")

# tools/screen.py, the check of the screened catalogs: without its lists it stops (2) and says how to go on; with
# --no-screen it reports them as not screened; with a list it flags what the list names and blots the word out.
none = {k: os.path.join(ROOT, 'no-such-dir', 'x.txt') for k in ('ND_SCREEN', 'ND_JUKEBOX_SCREEN', 'ND_GRAMOPHONE_SCREEN', 'ND_COMMERCIALS_SCREEN')}
r = subprocess.run([sys.executable, 'tools/screen.py'], cwd=ROOT, capture_output=True, text=True, env={**os.environ, **none}, timeout=300)
if r.returncode != 2 or '--no-screen' not in r.stderr:
    fails.append(f'screen.py without its lists: exit {r.returncode}, {r.stderr.strip()[-200:]}')
r = subprocess.run([sys.executable, 'tools/screen.py', '--no-screen'], cwd=ROOT, capture_output=True, text=True, env={**os.environ, **none}, timeout=300)
if r.returncode != 0 or r.stdout.count('NOT SCREENED') != 4:
    fails.append(f'screen.py --no-screen without its lists: exit {r.returncode}, {r.stdout.strip()[-300:]}')
with tempfile.TemporaryDirectory() as d:
    lst = os.path.join(d, 'gramophone.txt')
    open(lst, 'w').write('# match: anywhere\nargyle\n')  # in the Gramophone's first record, "Mary of Argyle"
    r = subprocess.run([sys.executable, 'tools/screen.py', 'gramophone'], cwd=ROOT, capture_output=True, text=True,
                       env={**os.environ, 'ND_GRAMOPHONE_SCREEN': lst}, timeout=300)
    if r.returncode != 1 or 'FLAGGED' not in r.stdout or 'argyle' in r.stdout.lower():
        fails.append(f'screen.py with a list naming one record: exit {r.returncode}, {r.stdout.strip()[-300:]}')
    # The Jukebox and the Gramophone share a list (2 Dec): the check warns when the two files differ above the
    # Gramophone's own last section, and not when they agree.
    jl, gl = os.path.join(d, 'jukebox.txt'), os.path.join(d, 'gramophone.txt')
    for juke, gram, warn in [('# shared\nzzqx\n', '# shared\nzzqx\n# Gramophone only: comedy\nqqzx\n', False),
                             ('# shared\nzzqx\n', '# shared\nzzqy\n# Gramophone only: comedy\nqqzx\n', True)]:
        open(jl, 'w').write(juke); open(gl, 'w').write(gram)
        r = subprocess.run([sys.executable, 'tools/screen.py', 'jukebox', 'gramophone'], cwd=ROOT, capture_output=True, text=True,
                           env={**os.environ, 'ND_JUKEBOX_SCREEN': jl, 'ND_GRAMOPHONE_SCREEN': gl}, timeout=300)
        if ('WARNING' in r.stdout) != warn:
            fails.append(f'screen.py {"missed" if warn else "warned of"} a difference between the shared lists: {r.stdout.strip()[:300]}')

# The troupe rule (minstrel troupes and blackface acts, by performer) is the same in the builder and in the check.
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import importlib.util
spec = importlib.util.spec_from_file_location('jcat', os.path.join(ROOT, 'research', 'jukebox', 'catalog.py'))
jcat = importlib.util.module_from_spec(spec); spec.loader.exec_module(jcat)
import screen
if jcat.TROUPE.pattern != screen.TROUPE.pattern or jcat.TROUPE.flags != screen.TROUPE.flags:
    fails.append('research/jukebox/catalog.py and tools/screen.py have different troupe rules')
for who, want in [('Minstrels [Victor Records group]', True), ('Imperial Minstrels', True), ('Black Face Eddie Ross', True),
                  ('Dinwiddie Colored Quartet', False), ('Coon-Sanders Original Nighthawk Orchestra', False)]:
    if bool(screen.TROUPE.search(who)) != want:
        fails.append(f'the troupe rule {"missed" if want else "caught"} {who}')

# Matt's holds stand without the lists: no record held for the Jukebox or the Gramophone is in that station's
# catalogs (its holiday records included) unless he has cleared it, and none is both held and cleared.
for st in ('jukebox', 'gramophone'):
    h = json.load(open(os.path.join(ROOT, 'research', st, 'held.json'), encoding='utf-8'))
    on = {e.split('|')[0] for e in json.load(open(os.path.join(ROOT, 'catalog', f'{st}.json'), encoding='utf-8'))['e']}
    on |= {e.split('|')[0] for e in json.load(open(os.path.join(ROOT, 'catalog', 'holiday.json'), encoding='utf-8')).get(st, {}).get('e', [])}
    both = set(h['ids']) & set(h.get('cleared', {}))
    if both:
        fails.append(f'{st}: {len(both)} records both held and cleared')
    aired = (set(h['ids']) - set(h.get('cleared', {}))) & on
    if aired:
        fails.append(f'{st}: {len(aired)} held records in the catalog, e.g. {sorted(aired)[0][:40]}')
    # A record Matt keeps for a season plays only then: never in the year-round catalog, and a Christmas one is
    # among the holiday records. It's an item, or one file of an item ("item/file") whose other sides play all year.
    keys = lambda es: {k for p in (e.split('|') for e in es) for k in (p[0], p[0] + '/' + p[1])}
    year_round = keys(json.load(open(os.path.join(ROOT, 'catalog', f'{st}.json'), encoding='utf-8'))['e'])
    hol = keys(json.load(open(os.path.join(ROOT, 'catalog', 'holiday.json'), encoding='utf-8')).get(st, {}).get('e', []))
    for i, why in h.get('reserved', {}).items():
        if i in year_round:
            fails.append(f'{st}: {i[:40]} is kept for a season but is in the year-round catalog')
        if why.startswith('Christmas') and i not in hol:
            fails.append(f'{st}: {i[:40]} is kept for Christmas but is not among the holiday records')
for f in fails:
    print('FAIL', f)
print('SCREEN TESTS FAILED' if fails else 'ALL SCREEN TESTS PASSED')
sys.exit(1 if fails else 0)
