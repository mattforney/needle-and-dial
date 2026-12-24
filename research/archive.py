# SPDX-License-Identifier: MPL-2.0
"""The Internet Archive, as every survey and lookup script asks it (audit M4, 4 Dec 2026).

Each station's scripts had their own copy of the same request and retry loop, and a fix to one never reached the
others. This is the one copy: a request retried on what passes (a timeout, a dropped connection, a garbled answer,
429 and the 5xx), waiting as long as a Retry-After asks; the scrape API's cursor loop; the advanced search. A 404 or
any other 4xx is an answer, not a hiccup, so it isn't asked again. Each script passes its own user agent
(agent('Jukebox survey')), so the Archive can tell them apart and reach the repository.

The scripts run where the Archive can be reached (GitHub's servers); tools/test_archive_lib.py tests this offline.
"""
import http.client
import json
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = 'https://github.com/mattforney/needle-and-dial'
BUSY = {429, 500, 502, 503, 504}
OPEN = urllib.request.urlopen  # what makes the request; a test puts a fake one here
SLEEP = time.sleep


def agent(what):
    """The user agent a script names itself by: 'needle-and-dial Jukebox survey (https://github.com/...)'."""
    return f'needle-and-dial {what} ({REPO})'


def _retry_after(e):
    try:
        return min(float(e.headers.get('Retry-After') or 0), 120)
    except (TypeError, ValueError, AttributeError):
        return 0


def get(url, ua, tries=4, timeout=90, pause=3, raw=False, text=False, headers=None, post=None):
    """The answer to a GET: parsed JSON, or the bytes (raw), or the text (text). Retried up to tries times on what
    passes, waiting pause, 2 pause, 3 pause... seconds between, or what a Retry-After asks (two minutes at most); any
    other HTTP error raises at once. post, if given, is applied to the parsed JSON (research/scrub.py's scrub)."""
    for k in range(tries):
        try:
            with OPEN(urllib.request.Request(url, headers={'User-Agent': ua, **(headers or {})}), timeout=timeout) as r:
                body = r.read()
            if raw:
                return body
            if text:
                return body.decode('utf-8', 'replace')
            data = json.loads(body)
            return post(data) if post else data
        except urllib.error.HTTPError as e:
            if e.code not in BUSY or k == tries - 1:
                raise
            wait = _retry_after(e) or pause * (k + 1)
        except (OSError, http.client.HTTPException, ValueError):  # a timeout, a dropped connection, half an answer
            if k == tries - 1:
                raise
            wait = pause * (k + 1)
        SLEEP(wait)


def scrape(q, fields, ua, count=10000, progress=False, most=None, **kw):
    """Every result of a query on the scrape API, page after page by its cursor. With most, a query that more items than
    that match is refused at its first page: the Archive read it some other way than it was meant."""
    out, cursor = [], None
    while True:
        d = get('https://archive.org/services/search/v1/scrape?' + urllib.parse.urlencode({'q': q, 'fields': fields, 'count': count, **({'cursor': cursor} if cursor else {})}), ua, **kw)
        if most and (d.get('total') or 0) > most:
            raise ValueError(f"{d['total']:,} items match, more than {most:,}: {q}")
        out += d.get('items', [])
        cursor = d.get('cursor')
        if progress:
            print('scraped', len(out), 'of', d.get('total'), flush=True)
        if not cursor:
            return out


def search(q, fields, ua, rows=500, sort='downloads desc', **kw):
    """The advanced search's first rows results, most downloaded first."""
    u = 'https://archive.org/advancedsearch.php?' + urllib.parse.urlencode({'q': q, 'fl[]': fields.split(','), 'rows': rows, 'output': 'json', 'sort[]': sort}, doseq=True)
    return get(u, ua, **kw).get('response', {}).get('docs', [])


def metadata(identifier, ua, **kw):
    """An item's metadata: what the Archive knows of it and of each of its files."""
    return get('https://archive.org/metadata/' + urllib.parse.quote(identifier), ua, **kw)


def download_url(identifier, name):
    """A file's download address, the one the radio plays (src/engine/01-basics.js's ia())."""
    return 'https://archive.org/download/' + urllib.parse.quote(identifier, safe='') + '/' + '/'.join(urllib.parse.quote(p, safe='') for p in name.split('/'))


def head(url, ua, tries=3, timeout=60, pause=3):
    """A HEAD request, the Archive's redirects followed, as a browser asks for a file: (status, the address that
    answered, its headers). A refusal (a 4xx) is an answer, returned, not raised; what passes is retried as get does."""
    for k in range(tries):
        try:
            with OPEN(urllib.request.Request(url, headers={'User-Agent': ua}, method='HEAD'), timeout=timeout) as r:
                return r.status, r.geturl(), dict(r.headers.items())
        except urllib.error.HTTPError as e:
            if e.code not in BUSY or k == tries - 1:
                return e.code, e.geturl() or url, dict(e.headers.items()) if e.headers else {}
            wait = _retry_after(e) or pause * (k + 1)
        except (OSError, http.client.HTTPException):
            if k == tries - 1:
                raise
            wait = pause * (k + 1)
        SLEEP(wait)
