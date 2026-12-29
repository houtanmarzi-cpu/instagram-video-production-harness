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
| 4D | **Creative Director** | lock the one-sentence vision + 3-5 frame reference board (needs step 1) | director.json |
| 5 | Storyboard | plan shots serving the locked vision | storyboard.json |
| 6 | Art Director | style + veto; on veto go to 5 (max 2) | art.json |
| 7 | Caption | texts | caption.json |
| 8 | script | `python $S check $R` | fix errors and rerun |
| 9 | **User** | show storyboard, style, caption; wait for a clear yes | |
| 10 | script | `python $S approve $R` (only after that yes) | approval.json |
| 11 | script | `python $S render $R [--music f] [--logo f] [--denoise]` | final.mp4, cover.jpg |
| 12 | script | `python $S qc $R` | qc.json, contact_final.jpg |
| 13 | **Identity Guardian** | compare every generated frame/clip with the locked identity reference; veto on face drift | identity.json |
| 14 | Reviewer | look at the images; judge brief and style | review.json |
| 14T | **Creative Director — taste gate** | taste checklist on sampled frames; veto separate from QC and Identity Guardian | taste.json |
| 15 | script | `python $S package $R` | bundle/ |

Steps 2-3 can run in parallel with step 1.

## Rules

- Never hand-edit qc.json or approval.json. A gate that fails means fix the cause.
- Any change to brief, storyboard or art needs a new user approval.
- Fix a failed check at its `return_to` step, max 2 times, then report to the user.
- Priority `speed`: skip steps 4 and 4V. Research or Viral Scout unavailable: continue without it and say so; never invent viral metrics.
- Viral Scout extracts patterns only: hook, structure, pacing, format. Never copy another creator's video, audio, text, or assets.
- **Identity Guardian (role 14) has veto power.** When a named character or presenter appears, lock an identity reference before generation: face, hair, eyes, moles/freckles, apparent age, build, and reference outfit. Run the guardian after every generated image or video clip and again before final QC, comparing sampled frames against the locked reference. If the face changed or became a different person, reject automatically and regenerate with the reference re-attached; max 2 fix attempts, then escalate to the human. Never ship a drifted face, and never beautify, de-age, or change ethnicity/gender of a real person's face.
- **Creative Director (role 15) owns the film's look and holds the taste veto, separate from technical QC and the Identity Guardian.** Before production, lock the overall vision in one sentence; every scene must serve it. Before rendering, build a visual reference board of 3-5 frames from strong films in the same style and judge composition, light and spacing against it, not by guesswork. Composition rules: on-screen text lives only inside the monitor/board being explained, never floating over the whole frame; presenter-to-monitor ratio stays fixed; negative space and safe margins are defined in the style system. Motion must be natural: ping-pong / forward-backward looping is forbidden — continuous motion or clean cuts only. Every Art Director choice carries a one-line reason; an unjustified choice is rejected. Before packaging, run the taste checklist (screenshot test, contrast, text hierarchy, clutter, presenter placement, monitor containment, natural motion); any "no" vetoes delivery and returns the film to the Art Director, max 2 times, then escalate to the human.
- Music and logo come from the user. Never download copyrighted music.
- Finish by giving the video, cover, caption and hashtags, QC table, sources, and
  one paragraph on the creative choices.

## Limits

Transitions are `cut` and `fade` only. Speed is one value per shot (no ramps).
Cropping is a fixed horizontal `focus_x` per shot (no face tracking).
No animated graphics beyond text fades. The script never publishes to Instagram.
