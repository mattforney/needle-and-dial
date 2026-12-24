#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""E-mail addresses out of what the research scripts save (audit S2, 3 Dec 2026): the repository is public.

The Archive's metadata names each item's uploader by e-mail address, and its adder, updater and curator fields do the
same. Those become a hash of the address ("sha256:" and 12 hex digits), so a builder can still tell one uploader from
another (research/numbers/curate.py keeps lists of them), but the repository is no list of addresses. Any other
address, a contact in an item's description say, becomes "[address]". A hash is no secret: anyone can still see an
item's uploader on archive.org.

The research scripts that save Archive metadata call scrub() before they write. Run as a script, it rewrites files
already saved, in place, keeping their layout; it is safe to run again. tools/test_privacy.py checks that no address
is left in the repository.

  python3 research/scrub.py FILE...     (.json, .json.gz or .md)
"""
import gzip
import hashlib
import json
import re
import sys

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
WHO = {'uploader', 'adder', 'updater', 'curation', 'curator'}  # fields that name an account by its address


def key(address):
    """An address as the builders keep it: a hash of the address, lower-cased."""
    return 'sha256:' + hashlib.sha256(address.strip().lower().encode()).hexdigest()[:12]


def scrub_text(s, who=False):
    return EMAIL.sub((lambda m: key(m.group(0))) if who else '[address]', s)


def scrub(x, field=None):
    """The same data with every address replaced: by its hash in an account's field, by [address] elsewhere."""
    if isinstance(x, dict):
        return {k: scrub(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [scrub(v, field) for v in x]
    if isinstance(x, str):
        return scrub_text(x, field in WHO)
    return x


def rewrite(path):
    gz = path.endswith('.gz')
    text = gzip.open(path, 'rt', encoding='utf-8').read() if gz else open(path, encoding='utf-8').read()
    if path.endswith('.md'):
        # a survey report: "uploader <address>" and its list of uploaders name accounts
        out = re.sub(r'(?i)(uploaders?:? )([^\n]*)', lambda m: m.group(1) + scrub_text(m.group(2), True), text)
        out = scrub_text(out)
    else:
        data = json.loads(text)
        indent = len(text.split('\n')[1]) - len(text.split('\n')[1].lstrip(' ')) if text.startswith('{\n') or text.startswith('[\n') else None
        compact = indent is None and '":' in text[:400] and '": ' not in text[:400]
        ascii_only = '\\u' in text and not any(ord(c) > 127 for c in text)
        out = json.dumps(scrub(data), indent=indent, ensure_ascii=ascii_only, separators=(',', ':') if compact else None)
        if text.endswith('\n'):
            out += '\n'
    if out == text:
        return False
    if gz:
        with gzip.open(path, 'wt', encoding='utf-8') as f:
            f.write(out)
    else:
        open(path, 'w', encoding='utf-8').write(out)
    return True


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(('rewrote ' if rewrite(p) else 'no address in ') + p)
