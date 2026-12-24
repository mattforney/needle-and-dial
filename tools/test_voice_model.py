# SPDX-License-Identifier: MPL-2.0
"""The voice model is pinned (audit D2): python3 tools/test_voice_model.py

tools/voices/model.py gets Kokoro's config, weights and voices from one commit on Hugging Face, and says what made a
take: the model, that commit and the kokoro release. Offline: Hugging Face, kokoro and torch are stood in for, so this
checks the wiring, not the voices. Also: nothing else in tools/voices builds a pipeline or fetches from the model's
main branch; kokoro is pinned in requirements/voices.in and .txt; every take on the air says what made it; and
approve.py keeps that when it puts takes on the air.
"""
import importlib.metadata
import json
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'voices'))
fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print('FAIL', what)


# Stand-ins: hf_hub_download notes what it was asked for and answers with a path in the cache.
asked = []


def hf_hub_download(repo_id, filename, revision=None, **kw):
    asked.append((repo_id, filename, revision))
    return f'/cache/{repo_id}/snapshots/{revision or "main"}/{filename}'


class KModel:
    def __init__(self, repo_id=None, config=None, model=None, disable_complex=False):
        self.repo_id, self.config, self.weights, self.device = repo_id, config, model, None

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        return self


class KPipeline:
    def __init__(self, lang_code, repo_id=None, model=True, **kw):
        self.lang_code, self.repo_id, self.model = lang_code, repo_id, model


hub = types.ModuleType('huggingface_hub')
hub.hf_hub_download = hf_hub_download
kokoro = types.ModuleType('kokoro')
kokoro.KModel, kokoro.KPipeline = KModel, KPipeline
torch = types.ModuleType('torch')
torch.cuda = types.SimpleNamespace(is_available=lambda: False)
sys.modules.update({'huggingface_hub': hub, 'kokoro': kokoro, 'torch': torch})
real_version = importlib.metadata.version
importlib.metadata.version = lambda name: '0.9.4' if name == 'kokoro' else real_version(name)

import model  # noqa: E402

check(re.fullmatch(r'[0-9a-f]{40}', model.MODEL_REVISION), f'the revision is a full commit hash: {model.MODEL_REVISION}')
k = model.Kokoro()
a, b, a2 = k.pipeline('a'), k.pipeline('b'), k.pipeline('a')
voice = k.voice('am_adam')
check(asked and all(r == model.MODEL_REPO and rev == model.MODEL_REVISION for r, _, rev in asked), f'everything fetched at the pinned commit: {asked}')
check(sorted(f for _, f, _ in asked) == sorted(['config.json', model.MODEL_FILE, 'voices/am_adam.pt']), f'what was fetched: {asked}')
check(k.model.config.endswith('/config.json') and k.model.weights.endswith('/' + model.MODEL_FILE) and model.MODEL_REVISION in k.model.weights, 'the model built from the pinned files')
check(k.model.device == 'cpu', 'on the CPU when there is no GPU')
check(a is a2 and a is not b and a.model is k.model and b.model is k.model and a.repo_id == model.MODEL_REPO, 'one pipeline a language, all on the one pinned model')
check(voice.endswith('/voices/am_adam.pt') and model.MODEL_REVISION in voice, f'a voice is its file at the pinned commit: {voice}')
check(k.made == {'model': model.MODEL_REPO, 'revision': model.MODEL_REVISION, 'kokoro': '0.9.4'}, f'what a take records: {k.made}')

# Nothing else builds a pipeline, or fetches from the model's main branch.
for f in sorted((ROOT / 'tools' / 'voices').glob('*.py')):
    src = f.read_text(encoding='utf-8')
    if f.name != 'model.py':
        check('KPipeline(' not in src and 'KModel(' not in src, f'{f.name} builds its own pipeline or model')
    for m in re.finditer(r'hf_hub_download\(([^)]*)\)', src):
        check('revision=' in m.group(1) or f.name == 'model.py', f'{f.name} fetches from Hugging Face without the revision: {m.group(0)}')

# kokoro pinned where the lock is made and in the lock.
ins = (ROOT / 'requirements' / 'voices.in').read_text(encoding='utf-8')
txt = (ROOT / 'requirements' / 'voices.txt').read_text(encoding='utf-8')
check(re.search(r'^kokoro==0\.9\.4\b', ins, re.M) and re.search(r'^kokoro==0\.9\.4\b', txt, re.M), 'kokoro 0.9.4 in requirements/voices.in and .txt')

# Every take on the air says what made it, and approve.py keeps it.
man = json.loads((ROOT / 'audio' / 'announcements' / 'manifest.json').read_text(encoding='utf-8'))
clips = [c for st in man['stations'] for c in st['clips']]
check(clips and all(c.get('made', {}).get('revision') and c['made'].get('model') and c['made'].get('kokoro') for c in clips),
      'a take on the air without its made: ' + ', '.join(c['file'] for c in clips if not c.get('made'))[:200])
check("'made'" in (ROOT / 'tools' / 'voices' / 'approve.py').read_text(encoding='utf-8'), 'approve.py keeps made')

print(f'{len(fails)} failures' if fails else f'voice model: all checks passed ({len(clips)} takes on the air, each with what made it)')
sys.exit(1 if fails else 0)
