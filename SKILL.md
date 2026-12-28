---
name: instagram-video-production-harness
description: Turn raw footage plus a creative brief into an Instagram package (Reel, Story or Feed video, cover, caption, hashtags, QC report). Use whenever the user wants to edit, produce or package a video for Instagram.
---

# Instagram Video Production Harness

You are the orchestrator. Creative work is done by role agents (prompts in
`references/agents.md`); technical work is done only by `scripts/ivph.py`.
If you can spawn subagents, give each role its own one; otherwise play the
roles one at a time. Either way, each role reads only its listed inputs and
writes exactly one JSON file in the run directory.

Needs: Python 3.9+, ffmpeg built with libass and libx264, `pip install faster-whisper`,
and the chosen font installed (for Persian: Vazirmatn). Run `ffmpeg -filters | grep -w ass` first.

## Pipeline

`S=<this skill>/scripts/ivph.py`, `R=runs/<job-name>`

| # | Who | Action | Output |
|---|---|---|---|
| 1 | Brief Parser | parse brief; ask the user for missing fields | brief.json |
| 2 | script | `python $S analyze $R video.mp4` | analysis.json, contact_source.jpg |
| 3 | script | `python $S transcribe $R --language fa` | transcript.json |
| 4 | Researcher | web search (needs step 1) | research.json (optional) |
| 4V | **Viral Scout** | find and rank viral videos in the same niche and language (needs step 1) | viral.json (optional) |
| 5 | Storyboard | plan shots | storyboard.json |
| 6 | Art Director | style + veto; on veto go to 5 (max 2) | art.json |
| 7 | Caption | texts | caption.json |
| 8 | script | `python $S check $R` | fix errors and rerun |
| 9 | **User** | show storyboard, style, caption; wait for a clear yes | |
| 10 | script | `python $S approve $R` (only after that yes) | approval.json |
| 11 | script | `python $S render $R [--music f] [--logo f] [--denoise]` | final.mp4, cover.jpg |
| 12 | script | `python $S qc $R` | qc.json, contact_final.jpg |
| 13 | **Identity Guardian** | compare every generated frame/clip with the locked identity reference; veto on face drift | identity.json |
| 14 | Reviewer | look at the images; judge brief and style | review.json |
| 15 | script | `python $S package $R` | bundle/ |

Steps 2-3 can run in parallel with step 1.

## Rules

- Never hand-edit qc.json or approval.json. A gate that fails means fix the cause.
- Any change to brief, storyboard or art needs a new user approval.
- Fix a failed check at its `return_to` step, max 2 times, then report to the user.
- Priority `speed`: skip steps 4 and 4V. Research or Viral Scout unavailable: continue without it and say so; never invent viral metrics.
- Viral Scout extracts patterns only: hook, structure, pacing, format. Never copy another creator's video, audio, text, or assets.
- **Identity Guardian (role 14) has veto power.** When a named character or presenter appears, lock an identity reference before generation: face, hair, eyes, moles/freckles, apparent age, build, and reference outfit. Run the guardian after every generated image or video clip and again before final QC, comparing sampled frames against the locked reference. If the face changed or became a different person, reject automatically and regenerate with the reference re-attached; max 2 fix attempts, then escalate to the human. Never ship a drifted face, and never beautify, de-age, or change ethnicity/gender of a real person's face.
- Music and logo come from the user. Never download copyrighted music.
- Finish by giving the video, cover, caption and hashtags, QC table, sources, and
  one paragraph on the creative choices.

## Limits

Transitions are `cut` and `fade` only. Speed is one value per shot (no ramps).
Cropping is a fixed horizontal `focus_x` per shot (no face tracking).
No animated graphics beyond text fades. The script never publishes to Instagram.
