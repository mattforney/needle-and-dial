# Experiments

The workflows of the one-off experiments that ran on branches of their own in November 2026, kept here as a record
after the branches were deleted on 4 Dec 2026 (audit P2). Together the branches held 99 MB of audio clips, three
quarters of the repository; everything else they held is now on `main`, beside the notes that use it.

| Workflow | What it did | Its record on `main` |
|---|---|---|
| `remeasure.yml` | measured every catalog file again through the page's 20 Hz high-pass | `research/loudness/remeasure/`, and `catalog/measurements.json` took its loudness and true peak |
| `trim-clips.yml` | rendered now-and-proposed clips of the trims Matt listened to on 27 Nov | `research/loudness/remeasure/clips/` and `TRIMS.md` |
| `limiter-clips.yml`, `limiter-check-2.yml` | rendered the limiter's listening clips, then checked the limiter again with the high-pass | `research/loudness/limiter/` and its `FINDINGS.md` |
| `safari-cbs.yml` | tried to reproduce, in WebKit on Linux and macOS, Safari ending the CBS ad the moment it began | `research/safari-cbs/` |

They are records, not workflows: GitHub runs only what is in `.github/workflows`. To run one again, put it there on
a branch of its name, and give it a way to start by hand (audit O4). Each wrote its clips to that branch; send them
to a branch the run replaces each time instead, as the voice auditions do (`save-results.yml`'s `branch:`), so the
clips never pile up in the repository's history. `tools/test_repo.py` keeps audio off `main` outside `audio/`.
