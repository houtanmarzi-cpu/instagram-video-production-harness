# Example invocation

## User brief

```text
Brief: "Reel 45s for a specialty coffee brand. Audience: 25-35 urban
professionals. Tone: warm, editorial. Goal: awareness. CTA: visit the shop.
Style: cinematic. Must include: pour shot, barista hands. Language: Persian."
Raw video: /footage/coffee_raw.mp4
```

## Orchestrator first response

```json
{
  "pipeline_state": {"step": 0, "status": "starting"},
  "execution_mode": "team",
  "brief_check": {
    "complete": true,
    "parsed": {
      "goal": "awareness",
      "audience": "25-35 urban professionals",
      "tone": "warm, editorial",
      "duration_target_sec": 45,
      "cta": "visit the shop",
      "visual_style": "cinematic",
      "must_include": ["pour shot", "barista hands"],
      "must_avoid": [],
      "language": "fa",
      "priority": "visual",
      "platform_format": "reel"
    }
  },
  "dispatch": ["BriefParser", "MediaAnalyzer", "Transcript", "Research", "ViralScout", "CreativeDirector", "IdentityGuardian"],
  "next": "awaiting STEP 1 results"
}
```

The pipeline then runs `scripts/ivph.py analyze` and `transcribe`,
the Creative Director locks the one-sentence vision and reference board,
builds storyboard and art direction as JSON files (every art choice with
a one-line reason, text inside the monitor only, no ping-pong motion), validates the plan
with `check`, and stops to show storyboard, style and caption. Only
after a clear yes does `approve` unlock `render`; the Identity Guardian
compares every generated frame with the locked identity reference and
vetoes face drift before `qc`, then the Creative Director's taste gate
and a visual review of the contact sheet pass before `package` produces
the bundle. The
script never publishes to Instagram.
