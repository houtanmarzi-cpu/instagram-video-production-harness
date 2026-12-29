# Instagram Video Production Harness (IVPH)

**Author:** Houtan Marzi · **License:** [CC BY 4.0](LICENSE) — attribution required

A 15-role orchestration harness that turns raw footage plus a creative
brief into a complete Instagram delivery package
(Reels / Feed / Story): final video, cover, caption, hashtags,
metadata, and a pipeline report — validated by a QC gate with veto
power.

[نسخه فارسی](README.fa.md)

## Why a harness?

A single prompt produces a single guess. This skill splits video
production into fifteen accountable roles — brief parsing, media
analysis, transcription, benchmark research, a Viral Scout that
finds and ranks genuinely viral videos in the same niche and
language by observed views, shares, saves, comments, growth
velocity, and format repetition, storyboard, art
direction, captioning, assembly, audio/subtitles, visual polish, an
Identity Guardian that vetoes any frame where the character's face drifts, the presenter's body size/scale jumps between clips, or noise/artifacts appear in a frame corner
drifts or becomes a different person, a Creative Director who locks
the film's one-sentence vision and holds a taste veto, QC, and packaging — each with a structured input/output contract. Creative
decisions trace back to the brief, the benchmark report, or the Art
Director's style system, and nothing ships without passing QC.

## Token-aware by design

The fifteen roles are a quality contract, not fifteen real agents for
every reel:

- **Solo mode** — one agent walks the checklist for a simple reel.
- **Team mode** — a coordinator plus at most three workers.
- **Full mode** — the complete roster, only when explicitly requested
  or clearly justified.

## Highlights

- Hook inside the first three seconds, enforced by the storyboard
  contract.
- A dedicated **Viral Scout** role: it searches recent viral videos
  in the same niche and language, ranks them only by metrics it
  actually observed (with source URL and check date), and extracts
  hook, structure, pacing, and format patterns for original reuse —
  never copying another creator's assets or text.
- An **Identity Guardian** role with veto power: a locked identity
  reference (face, hair, eyes, moles/freckles, apparent age, build,
  reference outfit) is compared against every generated frame and clip,
  with a similarity score and concrete drift issues. A changed face is
  rejected automatically; max two regeneration attempts, then human
  escalation.
- A **Creative Director** role (role 15) with a taste veto separate from
  technical QC and the Identity Guardian: the film's vision is locked in
  one sentence before production, a 3-5 frame reference board from strong
  same-style films anchors composition, on-screen text lives only inside
  the monitor/board being explained (never floating over the frame),
  ping-pong looping is forbidden in favour of natural continuous motion
  or clean cuts, every Art Director choice needs a one-line reason, and a
  pre-delivery taste checklist (screenshot test, contrast, hierarchy,
  clutter, placement) can veto the film.
- One binding `style_system` (palette, typography, safe zones, motion
  language) with an Art Director veto.
- QC veto with at most two retries per check, then human escalation
  with a diff report.
- First-class right-to-left support (Persian, Arabic, Hebrew, Urdu):
  correct shaping and reading order, visual frame inspection, and RTL
  text composited locally instead of trusting a video model to render
  it.
- Hash-bound human approval: storyboard, style and caption are shown
  first; rendering stays blocked until a clear yes, and any plan change
  invalidates the approval. The script never publishes.
- Patterns, never assets: benchmarks inform structure; nobody's video,
  music, logo, or text is copied.
- **Claim register:** every factual or performance claim is registered
  with evidence before rendering; unsupported claims are cut or stay
  pending. Viral never becomes false.
- **Hook scoring:** three hook candidates scored on specificity,
  front-loading, address and stakes; greeting/preamble openers are
  killed outright. Scoring removes weak hooks, it does not pick winners.
- **Structured handoffs:** every role ends with a handoff block
  (summary, decisions, open risks, next inputs) passed to the next role.
- **Two-phase QA:** pre-render QA on one immutable bundle (native
  stills, ~360px legibility check, contact sheet, transition slices),
  post-render decode/loudness/hash verification, hash-bound report
  invalidation.
- **Retention review:** weakest shot named; first frame, pacing,
  legibility, continuity and mobile readability judged before packaging.
- Caption checked at the fold: hook inside the first ~125 visible
  characters, one call to action, current hashtag cap.

## Requirements

- Python 3.9+
- ffmpeg built with `libass` and `libx264` (check: `ffmpeg -filters | grep -w ass`)
- `pip install faster-whisper` for transcription
- The chosen font installed (for Persian: Vazirmatn)

## Quick start

1. Copy the whole skill folder (`SKILL.md`, `references/`, `scripts/`)
   into your skills directory, e.g. `skills/instagram-video-production-harness/`.
2. Give a brief plus raw footage — see
   [`examples/example-invocation.md`](examples/example-invocation.md).
3. Creative roles write one JSON file each in the run directory;
   `scripts/ivph.py` does all technical work deterministically
   (`analyze`, `transcribe`, `check`, `approve`, `render`, `qc`, `package`).
4. Rendering is blocked until the user approves the plan; the approval
   is bound to a hash of brief + storyboard + art, so any later change
   needs a new approval. The script never publishes to Instagram.

## Repository layout

```
SKILL.md                          orchestrator instructions and pipeline
references/agents.md              role prompts and JSON contracts
scripts/ivph.py                   deterministic technical tools (ffmpeg)
README.md                         this file (English)
README.fa.md                      Persian documentation
LICENSE                           CC BY 4.0 with attribution terms
examples/example-invocation.md    worked example brief and first response
docs/poster.svg                   project poster
```

## Attribution

Created by **Houtan Marzi**. If you use or adapt this skill, keep the
author credit and license notice, per CC BY 4.0:

> Instagram Video Production Harness by Houtan Marzi, licensed under
> CC BY 4.0.
