#!/usr/bin/env python3
"""Branch previews (tools/pages.py, audit O2): python3 tools/test_pages.py

A branch's preview folder is a safe name made from the branch's, the same each time; CI's publish keeps the previews
of branches still on GitHub, whole, and drops the others; and nothing but a preview's own folder is copied, so a
folder named to climb out (..) or a link can't carry anything else into the site.
"""
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pages  # noqa: E402

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


for branch, want in [('audit-o2-m3', 'audit-o2-m3'), ('dependabot/npm_and_yarn/eslint-9.40.1', 'dependabot-npm_and_yarn-eslint-9.40.1'),
                     ('feature/6925 rotation!', 'feature-6925-rotation'), ('..', ''), ('../../etc', 'etc'), ('-x-', 'x'), ('_hidden', 'hidden'),
                     ('a' * 100, 'a' * 80), ('über', 'ber'), ('///', '')]:
    check(pages.slug(branch) == want, f'slug({branch!r}) is {pages.slug(branch)!r}, not {want!r}')
check(all(pages.SAFE.fullmatch(pages.slug(b)) for b in ['main', 'v1.2', 'x' * 200, 'a/b/c']), 'every slug made is a safe folder name')

with tempfile.TemporaryDirectory() as tmp:
    old, new = pathlib.Path(tmp) / 'old', pathlib.Path(tmp) / 'new'
    for name in ['audit-o2-m3', 'gone-branch', 'dependabot-npm_and_yarn-eslint-9.40.1']:
        (old / 'preview' / name / 'weeks').mkdir(parents=True)
        (old / 'preview' / name / 'index.html').write_text(name, encoding='utf-8')
        (old / 'preview' / name / 'weeks' / 'a.json').write_text('{}', encoding='utf-8')
    (old / 'preview' / '..hidden').mkdir()
    (old / 'preview' / 'stray.html').write_text('x', encoding='utf-8')
    (old / 'index.html').write_text('the live site', encoding='utf-8')
    (new / 'preview').mkdir(parents=True)
    kept, dropped = pages.keep(old, new, ['audit-o2-m3', 'dependabot/npm_and_yarn/eslint-9.40.1', 'main'])
    check(kept == ['audit-o2-m3', 'dependabot-npm_and_yarn-eslint-9.40.1'] and dropped == ['gone-branch'], f'kept {kept}, dropped {dropped}')
    check((new / 'preview' / 'audit-o2-m3' / 'weeks' / 'a.json').exists() and (new / 'preview' / 'audit-o2-m3' / 'index.html').read_text(encoding='utf-8') == 'audit-o2-m3',
          "a kept preview isn't whole")
    check(not (new / 'preview' / 'gone-branch').exists() and not (new / 'preview' / '..hidden').exists() and not (new / 'preview' / 'stray.html').exists(),
          'something besides the kept previews was copied')
    check(not (new / 'index.html').exists(), 'the live site was copied over the new build')
    # with no previews yet (the first publish after this), nothing to keep and nothing fails
    empty = pathlib.Path(tmp) / 'empty'
    empty.mkdir()
    check(pages.keep(empty, new, ['main']) == ([], []), 'no preview folder at all: nothing kept, nothing dropped')
    branches = pathlib.Path(tmp) / 'branches.txt'
    branches.write_text('main\naudit-o2-m3\n', encoding='utf-8')
    out = pathlib.Path(tmp) / 'out'
    (out / 'preview').mkdir(parents=True)
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('pages.py')), 'keep', str(old), str(out), str(branches)], capture_output=True, text=True)
    check(r.returncode == 0 and 'kept: audit-o2-m3;' in r.stdout and 'gone-branch' in r.stdout, f'the command line: {r.returncode} {r.stdout} {r.stderr}')
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('pages.py')), 'slug', '..'], capture_output=True, text=True)
    check(r.returncode == 1 and not r.stdout, 'slug of a name with nothing to make a folder from: no folder, and it fails')

# A publish never puts an older build over a newer one (audit O7): the site's version.json names the commit it was built
# from, and a commit main has after ours keeps the site as it is. Two merges a minute apart, a run each: the older one's
# publish, landing last, once took the newer one's off the site for 43 minutes.
check(pages.built_from('{"build": "9efe4ec 2026-12-08 03:51Z"}') == '9efe4ec', 'built_from: the commit in version.json')
check(pages.built_from('{"build": "a0a0e41+ 2026-12-08 18:22Z"}') == 'a0a0e41', 'built_from: a build from changed files still names its commit')
check(pages.built_from('not json') == '' and pages.built_from('{}') == '' and pages.built_from('{"build": 7}') == '', 'built_from: nothing to go by')
with tempfile.TemporaryDirectory() as tmp:
    def git(*a):
        return subprocess.run(['git', '-C', tmp, '-c', 'user.name=t', '-c', 'user.email=t@t', *a], capture_output=True, text=True, check=True).stdout.strip()
    git('init', '-q', '-b', 'main')
    shas = []
    for n in range(3):
        git('commit', '-q', '--allow-empty', '-m', str(n))
        shas.append(git('rev-parse', 'HEAD'))
    first, middle, last = shas
    check(pages.newer(tmp, last[:7], middle), 'the site has a later commit: not publishing the older one over it')
    check(not pages.newer(tmp, first[:7], middle), 'the site has an earlier commit: publish')
    check(not pages.newer(tmp, middle[:7], middle), 'the site has this commit already: publish again (a re-run)')
    check(not pages.newer(tmp, '1234567', middle) and not pages.newer(tmp, '', middle), "the site's commit unknown here, or none: publish")
    version = pathlib.Path(tmp) / 'version.json'
    version.write_text('{"build": "%s 2026-12-08 03:51Z"}' % last[:7], encoding='utf-8')
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('pages.py')), 'newer', str(version), middle], cwd=tmp, capture_output=True, text=True)
    check(r.returncode == 0 and 'not publishing' in r.stdout, f'the command line, site newer: {r.returncode} {r.stdout} {r.stderr}')
    r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('pages.py')), 'newer', str(version), last], cwd=tmp, capture_output=True, text=True)
    check(r.returncode == 1, f'the command line, site the same: {r.returncode} {r.stdout} {r.stderr}')

print(f'{len(fails)} FAILURES' if fails else 'ALL PREVIEW CHECKS PASSED')
sys.exit(1 if fails else 0)
