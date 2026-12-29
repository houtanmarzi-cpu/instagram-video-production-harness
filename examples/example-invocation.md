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
builds storyboard and art direction as JSON files (narrative spine, three
scored hook candidates with weak openers killed, a claim register where
every factual claim carries evidence or stays pending, every art choice
with a one-line reason, text inside the monitor only, no ping-pong
motion), each role ending with a structured handoff block for the next.
Pre-render QA judges the immutable plan bundle (native stills, ~360px
legibility, contact sheet, transition slices), `check` validates it, and
the pipeline stops to show storyboard, style and caption. Only after a
clear yes does `approve` unlock `render`; post-render `qc` decodes the
finished file and verifies loudness, duration and hashes, the Identity
Guardian vetoes face drift, and the Creative Director's taste gate plus
retention review (weakest shot named) pass before `package` produces the
bundle. The script never publishes to Instagram.
