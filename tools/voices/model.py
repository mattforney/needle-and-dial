# SPDX-License-Identifier: MPL-2.0
"""Kokoro's voice model, pinned (audit D2): its config, its weights and every voice come from Hugging Face at one
commit, through the kokoro release requirements/voices.txt pins, so a line recorded again in a year sounds like the
takes on the air. Each take records what made it (made): the model, its commit and the kokoro release.

The commit is the one every take so far was recorded from: the model's main branch hasn't moved since 10 April 2025
(checked 3 December 2026), and the takes were recorded in November 2026 with kokoro 0.9.4, still its latest
release. To move to a newer model, change MODEL_REVISION and record again: takes made before keep their own made.
"""
MODEL_REPO = 'hexgrad/Kokoro-82M'
MODEL_REVISION = 'f3ff3571791e39611d31c381e3a41a3af07b4987'  # "Update README.md", 10 Apr 2025
MODEL_FILE = 'kokoro-v1_0.pth'


class Kokoro:
    """The pinned model, a pipeline for each language it's asked for, and the pinned voices' files. Building it
    downloads the config and the weights (once: Hugging Face's cache keeps them)."""

    def __init__(self):
        from importlib.metadata import version

        import torch
        from huggingface_hub import hf_hub_download
        from kokoro import KModel

        self._get = lambda name: hf_hub_download(repo_id=MODEL_REPO, filename=name, revision=MODEL_REVISION)
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model = KModel(repo_id=MODEL_REPO, config=self._get('config.json'), model=self._get(MODEL_FILE)).to(device).eval()
        self.made = {'model': MODEL_REPO, 'revision': MODEL_REVISION, 'kokoro': version('kokoro')}
        self._pipes = {}

    def pipeline(self, lang):
        """The pipeline for a voice's language (its name's first letter: a American, b British)."""
        from kokoro import KPipeline

        if lang not in self._pipes:
            self._pipes[lang] = KPipeline(lang_code=lang, repo_id=MODEL_REPO, model=self.model)
        return self._pipes[lang]

    def voice(self, name):
        """A voice's file at the pinned commit, to give the pipeline in place of the voice's name (which it would
        fetch from the model's main branch). A voice the model doesn't have raises Hugging Face's own error."""
        path = self._get(f'voices/{name}.pt')
        assert path.endswith('.pt'), path  # how KPipeline knows a file from a name
        return path
