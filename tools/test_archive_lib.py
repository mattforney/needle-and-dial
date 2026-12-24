# SPDX-License-Identifier: MPL-2.0
"""Offline tests for research/archive.py, the Archive requests every survey and lookup script makes (audit M4):
python3 tools/test_archive_lib.py

A fake opener stands in for the Archive: what is retried and how long it waits, what isn't, the scrape API's cursor,
the advanced search's query, and the stations' own scripts going through it with their user agents (and 6925's and
the Jukebox's with the e-mail scrub on every answer).
"""
import email.message
import io
import json
import os
import pathlib
import socket
import sys
import urllib.error
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'research'))
import archive  # noqa: E402

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


class Answer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def http_error(code, retry_after=None):
    h = email.message.Message()
    if retry_after is not None:
        h['Retry-After'] = str(retry_after)
    return urllib.error.HTTPError('https://archive.org/x', code, 'error', h, io.BytesIO(b''))


def fake(*answers):
    """An opener that gives these answers in turn (bytes, a dict to send as JSON, or an exception to raise), and
    keeps each request."""
    seen, left = [], list(answers)

    def open_(req, timeout=None):
        seen.append((req.full_url, dict(req.header_items()), timeout))
        a = left.pop(0)
        if isinstance(a, BaseException):
            raise a
        return Answer(a if isinstance(a, bytes) else json.dumps(a).encode())
    return open_, seen


waits = []
archive.SLEEP = waits.append
UA = archive.agent('test')
check(UA == 'needle-and-dial test (https://github.com/mattforney/needle-and-dial)', 'the user agent names the script and the repository: ' + UA)

# A JSON answer, bytes, text, and post applied
archive.OPEN, seen = fake({'a': 1}, b'\x00\x01', 'café'.encode(), {'b': 2})
check(archive.get('https://archive.org/metadata/x', UA) == {'a': 1}, 'parsed JSON')
check(archive.get('https://archive.org/download/x/y.mp3', UA, raw=True) == b'\x00\x01', 'the bytes, with raw')
check(archive.get('https://archive.org/download/x/y.txt', UA, text=True) == 'café', 'the text, with text')
check(archive.get('https://archive.org/metadata/x', UA, post=lambda d: {**d, 'scrubbed': True}) == {'b': 2, 'scrubbed': True}, 'post applied to the answer')
check(all(h.get('User-agent') == UA for _, h, _ in seen) and seen[0][2] == 90, 'every request carries the user agent, and the timeout')

# Retried: a 503 (Retry-After 7), a 429, a dropped connection, a timeout, half an answer; waits pause, 2 pause...
waits.clear()
archive.OPEN, seen = fake(http_error(503, 7), http_error(429), urllib.error.URLError('reset'), socket.timeout('timed out'), b'{"half":', {'ok': True})
check(archive.get('https://archive.org/metadata/x', UA, tries=6, pause=3) == {'ok': True}, 'answered after five things that pass')
check(waits == [7, 6, 9, 12, 15], f'waits as long as Retry-After asks, else pause times the try: {waits}')

# Not retried: a 404 or a 403 is an answer
for code in (404, 403):
    waits.clear()
    archive.OPEN, seen = fake(http_error(code), {'never': 1})
    try:
        archive.get('https://archive.org/metadata/x', UA)
        check(False, f'HTTP {code} raised')
    except urllib.error.HTTPError as e:
        check(e.code == code and len(seen) == 1 and not waits, f'HTTP {code} raised at once, not asked again')

# Gives up after tries, raising the last error; a Retry-After is capped at two minutes
waits.clear()
archive.OPEN, seen = fake(http_error(429, 900), http_error(502), http_error(502))
try:
    archive.get('https://archive.org/metadata/x', UA, tries=3)
    check(False, 'gave up')
except urllib.error.HTTPError as e:
    check(e.code == 502 and len(seen) == 3 and waits == [120, 6], f'three tries, then the last error; Retry-After capped at 120 s: {waits}')

# The scrape API, page after page by its cursor, post on each page
archive.OPEN, seen = fake({'items': [{'identifier': 'a'}], 'cursor': 'C1', 'total': 2}, {'items': [{'identifier': 'b'}], 'total': 2})
got = archive.scrape('collection:x', 'identifier,title', UA, post=lambda d: {**d, 'items': [{**i, 'p': 1} for i in d['items']]})
q = [urllib.parse.parse_qs(urllib.parse.urlsplit(u).query) for u, _, _ in seen]
check(got == [{'identifier': 'a', 'p': 1}, {'identifier': 'b', 'p': 1}], 'every page, each through post: ' + repr(got))
check(q[0] == {'q': ['collection:x'], 'fields': ['identifier,title'], 'count': ['10000']} and q[1].get('cursor') == ['C1'], 'the query, then the cursor: ' + repr(q))

# A query that matches more than it may is refused at its first page, not read to its end
for most, pages in ((2, 2), (1, 1)):
    archive.OPEN, seen = fake({'items': [{'identifier': 'a'}], 'cursor': 'C1', 'total': 2}, {'items': [{'identifier': 'b'}], 'total': 2})
    try:
        n = len(archive.scrape('collection:x', 'identifier', UA, most=most))
    except ValueError as e:
        n = str(e)
    check(n == (2 if most == 2 else '2 items match, more than 1: collection:x') and len(seen) == pages, f'most={most}: {n!r}, {len(seen)} pages')

# The advanced search: each field a fl[], most downloaded first
archive.OPEN, seen = fake({'response': {'docs': [{'identifier': 'z'}]}})
check(archive.search('title:(xmas)', 'identifier,title', UA, rows=50) == [{'identifier': 'z'}], 'the docs')
q = urllib.parse.parse_qs(urllib.parse.urlsplit(seen[0][0]).query)
check(q == {'q': ['title:(xmas)'], 'fl[]': ['identifier', 'title'], 'rows': ['50'], 'output': ['json'], 'sort[]': ['downloads desc']}, 'the search query: ' + repr(q))
archive.OPEN, seen = fake({'metadata': {}})
archive.metadata('a b/c', UA)
check(seen[0][0] == 'https://archive.org/metadata/a%20b/c', 'an identifier quoted: ' + seen[0][0])

# A HEAD on a file's download address, as the radio asks for it: the status and the server that answered; a refusal
# is an answer, asked once; what passes is asked again
class Headed(Answer):
    status, url = 200, 'https://dn1.us.archive.org/0/items/a%20b/c%2Fd.mp3'

    def __init__(self, length='12'):
        super().__init__(b'')
        h = email.message.Message()
        h['Content-Length'] = length
        self.headers = h

    def geturl(self):
        return self.url


def fake_head(*answers):
    seen, left = [], list(answers)

    def open_(req, timeout=None):
        seen.append((req.full_url, req.get_method(), dict(req.header_items())))
        a = left.pop(0)
        if isinstance(a, BaseException):
            raise a
        return a
    return open_, seen


url = archive.download_url('a b', 'c/d e.mp3')
check(url == 'https://archive.org/download/a%20b/c/d%20e.mp3', 'a download address, its folders kept: ' + url)
archive.OPEN, seen = fake_head(Headed())
got = archive.head(url, UA)
check(got[0] == 200 and got[1].startswith('https://dn1.') and got[2].get('Content-Length') == '12', 'what answered: ' + repr(got))
check(seen[0][1] == 'HEAD' and seen[0][2].get('User-agent') == UA, 'a HEAD, with the user agent: ' + repr(seen[0]))
archive.OPEN, seen = fake_head(http_error(403))
got = archive.head(url, UA)
check(got[0] == 403 and len(seen) == 1, 'a refusal returned, asked once: ' + repr((got, len(seen))))
waits.clear()
archive.OPEN, seen = fake_head(http_error(503), socket.timeout('slow'), Headed())
check(archive.head(url, UA)[0] == 200 and len(seen) == 3 and waits == [3, 6], 'a 503 and a timeout asked again: ' + repr(waits))
archive.OPEN, seen = fake_head(http_error(503), http_error(503), http_error(503))
check(archive.head(url, UA)[0] == 503 and len(seen) == 3, 'busy every time: the last answer')

# The stations' scripts go through it, each with its own user agent; 6925's and the Jukebox's scrub every answer
ADDRESS = 'someone' + '@' + 'example.com'
for script, scrubbed in [('research/numbers/survey.py', True), ('research/jukebox/survey.py', True), ('research/mission/survey.py', True), ('research/library/survey.py', True),
                         ('research/christmas/survey.py', False), ('research/christmas/details.py', False)]:
    here = ROOT / os.path.dirname(script)
    sys.path.insert(0, str(here))
    name = script.replace('/', '_').replace('.py', '')
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.path.remove(str(here))
    archive.OPEN, seen = fake({'metadata': {'uploader': ADDRESS}})
    got = mod.get('https://archive.org/metadata/x')
    check(seen[0][1].get('User-agent') == mod.UA and mod.UA.startswith('needle-and-dial '), f'{script}: its own user agent')
    check((ADDRESS not in json.dumps(got)) == scrubbed, f'{script}: {"no" if scrubbed else "an"} e-mail address in what it keeps')
sys.path.insert(0, str(ROOT / 'tools'))
import rights  # noqa: E402
archive.OPEN, seen = fake({'metadata': {}})
rights.get('https://archive.org/metadata/x')
check(seen[0][1].get('User-agent') == rights.UA, 'tools/rights.py: its own user agent')

print(f'{len(fails)} FAILURES' if fails else 'ALL ARCHIVE-LIBRARY TESTS PASSED')
sys.exit(1 if fails else 0)
