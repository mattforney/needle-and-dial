#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Where the news's recordings are kept: the news-audio branch, not main. A day's news is some 3 MB, every day of the
year, which main's 200 MB (tools/test_repo.py) couldn't hold for long, nor its history (audit P2: clips go to a branch
that holds only what it needs, replaced each time). So the branch holds the recordings of the days still to air and
the last KEEP_DAYS days, those a week drafted and not yet over names, and their manifest (tools/news/record.py's, a day
at a time); catalog/news.json on main names the files a day airs (tools/news/approve.py), and the build fetches those
from the branch (tools/build.py news_audio). The branch keeps no history and nothing protects its content, so each file
is checked against the hash in its name as it's fetched, and one the branch has lost, or has with other content, comes
from the copy the site serves (gh-pages; audits S10 and A15, 21 Dec 2026).

  python3 tools/news/store.py get STORE_DIR              # the branch as it is, into a directory (approve.py's)
  python3 tools/news/store.py todo STORE_DIR [DAY ...]   # "days=" the days whose copy the store hasn't recorded as it stands
                                                         # (every day with copy from KEEP_DAYS back, without DAYs)
  python3 tools/news/store.py add RUN_DIR STORE_DIR      # a recording into the store (.github/workflows/news.yml)
"""
import datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO = os.environ.get('ND_REPO') or ROOT  # the clone to ask git in: a scratch copy of the tree (tools/test_next_week.py) has none of its own
BRANCH = 'news-audio'
SITE = 'gh-pages'  # the site as it is on the air, its newscasts in audio/news/
REF = 'refs/remotes/origin/' + BRANCH
KEEP_DAYS = 21  # days back a recording stays: a week whose snapshot is late still finds its news (tools/build.py in_effect)
NOTE = ('The news\'s recordings (tools/news/store.py): each day\'s pieces as tools/news/record.py made them, for the days '
        'still to air and the last few. catalog/news.json on main names the ones that air.')


def eastern_today():
    """Today's date in New York, which the news is dated by (UTC less five hours is near enough for keeping files)."""
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)).date()


def aired(catalog=None):
    """The files catalog/news.json names, by day."""
    p = catalog or os.path.join(ROOT, 'catalog', 'news.json')
    if not os.path.exists(p):
        return {}
    return {dy: {e.split('|')[0] for e in x.get('p', {}).values()} for dy, x in json.load(open(p, encoding='utf-8')).get('d', {}).items()}


def drafted(today, snapshots=None):
    """The files named by the weeks drafted (snapshots/) and not yet over. A piece recorded and approved again after its
    week was drafted leaves the draft naming the recording before, which the store dropped (audit A15)."""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from ndlib import news_files
    out = set()
    for p in sorted(glob.glob(os.path.join(snapshots or os.path.join(ROOT, 'snapshots'), '????-??-??.json'))):
        if datetime.date.fromisoformat(os.path.basename(p)[:10]) + datetime.timedelta(days=7) > today:
            with open(p, encoding='utf-8') as f:
                out |= news_files(json.load(f)['catalog'])
    return out


def add(run, store, today=None, catalog=None, snapshots=None):
    """A recording's days into the store: each day recorded replaces the day's entry, and the files of days before the
    last KEEP_DAYS go, as does a replaced recording that neither catalog/news.json nor a week drafted and not yet over
    names. One the store should keep and hasn't comes from the site's copy. Where the site hasn't it either, the run stops;
    but a recording just replaced, or one that only a drafted week names, is said to be gone, so a day lost can be
    recorded again (docs/runbook.md)."""
    today = today or eastern_today()
    first = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    sm = os.path.join(store, 'manifest.json')
    old = json.load(open(sm, encoding='utf-8')) if os.path.exists(sm) else {'days': {}}
    new = json.load(open(os.path.join(run, 'manifest.json'), encoding='utf-8'))
    days = {dy: x for dy, x in old.get('days', {}).items() if dy >= first}
    for dy, x in new['days'].items():
        days[dy] = dict(x, made=new.get('made') or old.get('days', {}).get(dy, {}).get('made'))  # a day kept whole keeps its own
        for p in x['pieces'].values():
            shutil.copyfile(os.path.join(run, p['file']), os.path.join(store, p['file']))
    named = aired(catalog)
    must = {p['file'] for x in days.values() for p in x['pieces'].values()} | {f for dy, fs in named.items() if dy >= first and dy not in new['days'] for f in fs}
    keep = must | {f for dy, fs in named.items() if dy >= first for f in fs} | drafted(today, snapshots)
    gone = 0
    for f in os.listdir(store):
        if f.endswith('.mp3') and f not in keep:
            os.remove(os.path.join(store, f))
            gone += 1
    missing, _ = get([f for f in keep if not os.path.exists(os.path.join(store, f))], store, (SITE,))
    if must & set(missing):
        sys.exit(f"the store hasn't {', '.join(sorted(must & set(missing))[:5])}, which it should keep")
    if missing:
        print(f"store: named by a drafted week, or replaced, and nowhere to be found: {', '.join(missing)}")
    with open(sm, 'w', encoding='utf-8') as fh:
        json.dump({'note': NOTE, 'days': dict(sorted(days.items()))}, fh, ensure_ascii=False, indent=1)
    print(f"store: {len(new['days'])} days recorded, {len(days)} kept, {len(keep) - len(missing)} files, {gone} gone")


def fetch_branch(branch=BRANCH):
    """A branch from GitHub, as refs/remotes/origin/<branch> in this clone (a shallow fetch: one commit; the news-audio
    branch holds no history)."""
    r = subprocess.run(['git', '-C', REPO, 'fetch', '-q', '--depth=1', 'origin', f'+refs/heads/{branch}:refs/remotes/origin/{branch}'], capture_output=True, text=True)
    return r.returncode == 0, r.stderr.strip()


def as_named(name, body):
    """Whether a file is the recording its name was given for: record.py ends each name with the first ten digits of its
    content's SHA-256. What Matt approved is a name, in catalog/news.json."""
    m = re.fullmatch(r'[\w.-]+-([0-9a-f]{10})\.mp3', name)
    return bool(m) and hashlib.sha256(body).hexdigest().startswith(m.group(1))


def get(names, dest, branches=(BRANCH, SITE)):
    """Recordings into dest by their names, each as its name says (as_named), from the news-audio branch or, failing
    that, from the copy the site serves: the names neither has, and what git said."""
    os.makedirs(dest, exist_ok=True)
    missing, said = sorted(names), []
    for branch in branches:
        if not missing:
            break
        ok, err = fetch_branch(branch)
        if not ok:
            said.append(err)
            continue
        got = []
        for n in missing:
            r = subprocess.run(['git', '-C', REPO, 'show', f"refs/remotes/origin/{branch}:{'audio/news/' if branch == SITE else ''}{n}"], capture_output=True)
            if r.returncode:
                continue
            if not as_named(n, r.stdout):
                print(f"{'::warning::' if os.environ.get('GITHUB_ACTIONS') else ''}news: {n} on the {branch} branch isn't the recording its name was given for")
                continue
            with open(os.path.join(dest, n), 'wb') as f:
                f.write(r.stdout)
            got.append(n)
        if got and branch == SITE:
            print(f"{'::warning::' if os.environ.get('GITHUB_ACTIONS') else ''}news: {len(got)} from the site's own copy, which the {BRANCH} branch hasn't: {', '.join(got[:5])}{' …' if len(got) > 5 else ''}")
        missing = [n for n in missing if n not in got]
    return missing, '; '.join(said)


def get_all(dest):
    """The whole branch into dest: its manifest and every file it keeps (approve.py's, and news.yml's before it adds a
    recording). Nothing, if the branch isn't there yet; a failure to reach it stops, so a store is never replaced by a
    recording alone."""
    os.makedirs(dest, exist_ok=True)
    r = subprocess.run(['git', '-C', REPO, 'ls-remote', '--exit-code', 'origin', f'refs/heads/{BRANCH}'], capture_output=True, text=True)
    if r.returncode == 2:
        print(f'store: no {BRANCH} branch yet')
        return
    ok, err = fetch_branch()
    if r.returncode or not ok:
        sys.exit(f"can't fetch the {BRANCH} branch: {r.stderr.strip() or err}")
    with tempfile.TemporaryDirectory() as t:
        tar = os.path.join(t, 'store.tar')
        subprocess.run(['git', '-C', REPO, 'archive', '-o', tar, REF], check=True)
        subprocess.run(['tar', '-xf', tar, '-C', dest], check=True)


def recorded(where, day, c):
    """The pieces of a day the store has recorded from its copy as it stands (newscopy.read: the same stories, their
    names said the same way), by key: their manifest entries."""
    sm = os.path.join(where, 'manifest.json')
    rec = json.load(open(sm, encoding='utf-8'))['days'].get(day, {}).get('pieces', {}) if os.path.exists(sm) else {}
    return {k: e for k, e in rec.items() if k in c['p'] and e.get('copy') == c['p'][k]['hash'] and os.path.exists(os.path.join(where, e['file']))}


def todo(where, days):
    """The days whose copy the store hasn't recorded as it stands: a piece missing, recorded from other copy or no longer in
    it, or the day's date line changed."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import newscopy
    sm = os.path.join(where, 'manifest.json')
    have = json.load(open(sm, encoding='utf-8'))['days'] if os.path.exists(sm) else {}
    said, out = newscopy.voices(), []
    for day in days:
        if not os.path.exists(newscopy.path(day)):
            continue
        c, _ = newscopy.read(day, said)
        was = have.get(day, {})
        if set(recorded(where, day, c)) != set(c['p']) or set(was.get('pieces', {})) - set(c['p']) or was.get('src') != c['src']:
            out.append(day)
    return out


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == 'todo':
        print('days=' + ' '.join(todo(sys.argv[2], newscopy_days(sys.argv[3:]))))
    elif len(sys.argv) == 4 and sys.argv[1] == 'add':
        os.makedirs(sys.argv[3], exist_ok=True)
        add(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == 'get':
        get_all(sys.argv[2])
    else:
        sys.exit(__doc__)


def newscopy_days(args):
    """The days asked for, or every day with copy from KEEP_DAYS back (a change to news/pron.txt can touch any)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import newscopy
    return newscopy.days_of(' '.join(args)) if args else newscopy.copy_days((eastern_today() - datetime.timedelta(days=KEEP_DAYS)).isoformat())


if __name__ == '__main__':
    main()
