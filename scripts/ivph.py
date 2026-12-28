#!/usr/bin/env python3
"""IVPH deterministic tools. Usage: ivph.py <command> RUN_DIR [args]"""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

SIZES = {"reel": (1080, 1920), "story": (1080, 1920), "feed": (1080, 1350)}
MIN_SAFE = {"reel": (250, 350, 60), "story": (250, 340, 60), "feed": (60, 60, 60)}

def die(msg): sys.exit("ERROR: " + msg)

def sh(cmd, cwd=None):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace", cwd=cwd)
    if p.returncode: die(f"{cmd[0]} failed:\n{p.stderr[-2000:]}")
    return p

def load(run, name, required=True):
    f = run / f"{name}.json"
    if not f.exists():
        if required: die(f"missing {f}")
        return None
    return json.loads(f.read_text(encoding="utf-8"))

def save(run, name, data):
    (run / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def probe(path):
    return json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)

def stream(info, kind):
    return next((s for s in info["streams"] if s["codec_type"] == kind), None)

def loudness(path):
    err = sh(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr
    return json.loads(err[err.rindex("{"):err.rindex("}") + 1])

def analyze(run, a):
    run.mkdir(parents=True, exist_ok=True)
    src = Path(a.video).resolve()
    info = probe(src); v = stream(info, "video")
    if not v: die("no video stream")
    has_audio = stream(info, "audio") is not None
    dur = float(info["format"]["duration"])
    err = sh(["ffmpeg", "-hide_banner", "-i", src, "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"]).stderr
    cuts = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", err)] + [dur]
    sil, lufs = [], None
    if has_audio:
        err = sh(["ffmpeg", "-hide_banner", "-i", src, "-vn", "-af", "silencedetect=n=-35dB:d=0.6", "-f", "null", "-"]).stderr
        starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
        ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
        sil = [{"start": max(0, s), "end": e} for s, e in zip(starts, ends + [dur])]
        lufs = loudness(src)["input_i"]
    num, den = map(int, v["avg_frame_rate"].split("/"))
    flags = []
    if min(v["width"], v["height"]) < 1080: flags.append("low_resolution_will_upscale")
    if v["width"] > v["height"]: flags.append("landscape_will_crop")
    if not has_audio: flags.append("no_audio")
    save(run, "analysis", {"source": str(src), "duration_sec": round(dur, 3), "resolution": f'{v["width"]}x{v["height"]}',
         "fps": round(num / den, 2) if den else 0, "audio": {"has_audio": has_audio, "loudness_lufs": lufs},
         "scenes": [{"start": round(s, 2), "end": round(e, 2)} for s, e in zip(cuts, cuts[1:])],
         "silences": sil, "quality_flags": flags})
    # contact sheet so the LLM agents can actually see the footage
    step = max(dur / 16, 0.1)
    sh(["ffmpeg", "-y", "-i", src, "-vf", f"fps=1/{step},scale=270:-2,tile=4x4", "-frames:v", "1", run / "contact_source.jpg"])
    print(f"analysis.json + contact_source.jpg (frame every {step:.2f}s, left to right)")

def transcribe(run, a):
    an = load(run, "analysis")
    if not an["audio"]["has_audio"]:
        save(run, "transcript", {"language": None, "segments": []}); return
    try: from faster_whisper import WhisperModel
    except ImportError: die("pip install faster-whisper  (or write transcript.json by hand)")
    model = WhisperModel(a.model, compute_type="int8")
    segs, info = model.transcribe(an["source"], word_timestamps=True, vad_filter=True, language=a.language)
    save(run, "transcript", {"language": info.language, "segments": [
        {"start": s.start, "end": s.end, "text": s.text.strip(),
         "words": [{"w": w.word.strip(), "s": w.start, "e": w.end} for w in s.words]} for s in segs]})
    print("transcript.json written; proofread it before rendering")

def timeline(sb):
    out, t = [], 0.0
    for s in sb["shots"]:
        d = (s["source_out"] - s["source_in"]) / s.get("speed", 1.0)
        out.append((s, t, t + d)); t += d
    return out, t

def validate(run):
    brief, an, sb, art, cap = [load(run, n) for n in ("brief", "analysis", "storyboard", "art", "caption")]
    e = []
    for k in ("goal", "audience", "tone", "duration_target_sec", "cta", "platform_format", "language"):
        if not brief.get(k): e.append(f"brief.{k} missing")
    if brief.get("platform_format") not in SIZES: e.append("brief.platform_format must be reel|feed|story")
    if e: die("\n".join(e))
    if not sb.get("shots"): die("storyboard.shots is empty")
    for s in sb["shots"]:
        i = s.get("id")
        if not 0 <= s["source_in"] < s["source_out"] <= an["duration_sec"] + 0.05: e.append(f"shot {i}: range outside source")
        if not 0.5 <= s.get("speed", 1.0) <= 2: e.append(f"shot {i}: speed must be 0.5-2")
        if s.get("transition", "cut") not in ("cut", "fade"): e.append(f"shot {i}: transition must be cut|fade")
        if not s.get("purpose"): e.append(f"shot {i}: purpose missing")
    if e: die("\n".join(e))
    total = timeline(sb)[1]; target = brief["duration_target_sec"]
    if abs(total - target) > target * 0.1: e.append(f"duration {total:.1f}s not within 10% of {target}s")
    if total > 90: e.append("duration over 90s")
    if not sb.get("hook", {}).get("text"): e.append("storyboard.hook.text missing")
    covered = {x for s in sb["shots"] for x in s.get("covers", [])}
    e += [f"must_include not covered by any shot: {m}" for m in brief.get("must_include", []) if m not in covered]
    if art.get("veto"): e.append("Art Director veto is true")
    safe = art["style_system"]["safe_zones"]
    for k, m in zip(("top", "bottom", "sides"), MIN_SAFE[brief["platform_format"]]):
        if safe.get(k, 0) < m: e.append(f"safe_zones.{k} must be >= {m}")
    if len(cap.get("caption", "")) > 2200: e.append("caption over 2200 chars")
    if not 8 <= len(cap.get("hashtags", [])) <= 15: e.append("need 8-15 hashtags")
    if e: die("\n".join(e))
    return brief, an, sb, art, cap

def plan_hash(run):
    return hashlib.sha256(b"".join((run / f"{n}.json").read_bytes() for n in ("brief", "storyboard", "art"))).hexdigest()

def check(run, a):
    validate(run); print("plan OK")

def approve(run, a):
    validate(run); save(run, "approval", {"plan_sha256": plan_hash(run)}); print("approved")

def ass_color(hexa):
    h = hexa.lstrip("#"); return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()

def ts(t):
    cs = round(t * 100); return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"

def clean(text): return text.replace("{", "(").replace("}", ")").replace("\n", "\\N")

def write_ass(path, w, h, art, events, title_shift=0):
    st = art["style_system"]; ty = st["typography"]; safe = st["safe_zones"]; tx = st.get("text_style", {})
    font = ty.get("font_family") or "DejaVu Sans"; sizes = ty.get("sizes", {})
    prim = ass_color(st["palette"]["primary"]); acc = ass_color(st["palette"]["accent"])
    outline = 4 if tx.get("stroke", True) else 0; shadow = 2 if tx.get("shadow", True) else 0
    border = 3 if tx.get("background") == "box" else 1
    def style(name, size, color, align, mv):  # Encoding -1: libass detects RTL/LTR
        return f"Style: {name},{font},{size},{color},{color},&H00101010,&H80000000,-1,0,0,0,100,100,0,0,{border},{outline},{shadow},{align},{safe['sides']},{safe['sides']},{mv},-1"
    lines = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 0", "",
        "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
        style("Sub", sizes.get("subtitle", 58), prim, 2, safe["bottom"]),
        style("Title", sizes.get("title", 80), prim, 8, safe["top"] + title_shift),
        style("CTA", sizes.get("cta", 70), acc, 5, 0), "",
        "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    lines += [f"Dialogue: 0,{ts(s)},{ts(e)},{n},,0,0,0,,{{\\fad(120,80)}}{clean(t)}" for s, e, n, t in events if e > s and t]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def subtitles(tr, sb, fixes):
    """Map source-time words onto the output timeline (cuts and speed included)."""
    ev = []
    for shot, start, end in timeline(sb)[0]:
        sp = shot.get("speed", 1.0); group = []
        words = [w for g in tr["segments"] for w in g["words"] if shot["source_in"] <= (w["s"] + w["e"]) / 2 < shot["source_out"]]
        for i, w in enumerate(words):
            group.append(w)
            nxt = words[i + 1] if i + 1 < len(words) else None
            if not nxt or len(group) == 4 or nxt["s"] - w["e"] > 0.5 or w["w"][-1:] in ".!?؟":
                s = start + max(0, group[0]["s"] - shot["source_in"]) / sp
                e = min(end, start + (w["e"] - shot["source_in"]) / sp)
                text = " ".join(x["w"] for x in group)
                for old, new in fixes.items(): text = text.replace(old, new)
                ev.append((s, e, "Sub", text)); group = []
    return ev

def vfilter(w, h, art, run, focus=0.5):
    g = art["style_system"].get("grade", {})
    f = [f"scale={w}:{h}:force_original_aspect_ratio=increase", f"crop={w}:{h}:(iw-ow)*{float(focus)}:(ih-oh)/2", "setsar=1",
         f"eq=contrast={g.get('contrast', 1.0)}:saturation={g.get('saturation', 1.0)}"]
    t = g.get("temperature", 0)  # -0.3 (cool) .. 0.3 (warm)
    if t: f.append(f"colorbalance=rm={t}:bm={-t}")
    if g.get("lut"):
        lut = Path(g["lut"]).resolve()
        if not lut.exists(): die(f"LUT not found: {lut}")
        shutil.copy(lut, run / "grade.cube"); f.append("lut3d=grade.cube")
    return ",".join(f)

def render(run, a):
    run = run.resolve()
    brief, an, sb, art, cap = validate(run)
    ap = load(run, "approval", required=False)
    if not ap or ap["plan_sha256"] != plan_hash(run): die("plan not approved (or changed since approval). Run: approve")
    tr = load(run, "transcript")
    w, h = SIZES[brief["platform_format"]]; src = an["source"]; has_audio = an["audio"]["has_audio"]
    shots, total = timeline(sb)
    over = {d["shot_id"]: d for d in art.get("shot_directions", [])}
    cmd, graph, pads = ["ffmpeg", "-y"], [], ""
    for i, (s, start, end) in enumerate(shots):
        sp = s.get("speed", 1.0); d = end - start
        cmd += ["-ss", s["source_in"], "-t", s["source_out"] - s["source_in"], "-i", src]
        look = art
        if over.get(s["id"], {}).get("grade_override"):
            look = json.loads(json.dumps(art)); look["style_system"].setdefault("grade", {}).update(over[s["id"]]["grade_override"])
        fade = f",fade=t=in:d=0.25,fade=t=out:st={max(0, d-0.25)}:d=0.25" if s.get("transition") == "fade" else ""
        graph.append(f"[{i}:v]setpts=(PTS-STARTPTS)/{sp},fps=30,{vfilter(w, h, look, run, s.get('focus_x', 0.5))},tpad=stop_mode=clone:stop_duration=1,trim=duration={d},format=yuv420p{fade}[v{i}]")
        if has_audio:
            graph.append(f"[{i}:a]asetpts=PTS-STARTPTS,atempo={sp},aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={d}[a{i}]")
        else:
            graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d}[a{i}]")
        pads += f"[v{i}][a{i}]"
    graph.append(f"{pads}concat=n={len(shots)}:v=1:a=1[vc][ac]")

    events = subtitles(tr, sb, sb.get("subtitle_fixes", {}))
    hook = sb["hook"]; events.append((hook.get("start", 0), hook.get("end", 3), "Title", hook["text"]))
    for s, start, end in shots:
        t = over.get(s["id"], {}).get("text_overlay")
        if t: events.append((max(start, hook.get("end", 3)), end, "Title", t))
    c = sb.get("cta_placement") or {}
    events.append((c.get("start", total - 3), total, "CTA", c.get("text") or brief["cta"]))
    top_logo = a.logo and art["style_system"].get("logo_placement") != "bottom-right"
    write_ass(run / "text.ass", w, h, art, events, 190 if top_logo else 0)

    vout = "vc"; aout = "ac"; n = len(shots)
    logo = a.logo and Path(a.logo).resolve()
    if logo:
        cmd += ["-i", logo]; safe = art["style_system"]["safe_zones"]
        right = art["style_system"].get("logo_placement") == "bottom-right"
        x = f"W-w-{safe['sides']}" if right else str(safe["sides"])
        y = f"H-h-{safe['bottom']}" if right else str(safe["top"])
        graph.append(f"[{n}:v]scale=160:160:force_original_aspect_ratio=decrease[lg];[vc][lg]overlay={x}:{y}[vl]"); vout = "vl"; n += 1
    graph.append(f"[{vout}]ass=text.ass[vf]")
    if a.music:
        cmd += ["-stream_loop", "-1", "-i", Path(a.music).resolve()]
        graph.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={total},volume={0.25 if has_audio else 0.9},afade=t=out:st={max(0, total-1.5)}:d=1.5[mu]")
        if has_audio:
            graph.append("[ac]asplit[voice][key];[mu][key]sidechaincompress=threshold=0.03:ratio=8[duck];[voice][duck]amix=inputs=2:duration=first:normalize=0[am]")
            aout = "am"
        else: aout = "mu"
    pre = ["-af", "highpass=f=80,afftdn"] if a.denoise else []
    graph_text = ";".join(graph)
    if a.denoise: graph_text += f";[{aout}]highpass=f=80,afftdn[dn]"; aout = "dn"
    if aout != "ac" and not has_audio: graph_text += ";[ac]anullsink"
    cmd += ["-filter_complex", graph_text, "-map", "[vf]", "-map", f"[{aout}]", "-c:v", "libx264", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-t", total, "mixed.mov"]
    sh(cmd, cwd=run)

    m = loudness(run / "mixed.mov")
    af = []
    if m["input_i"] != "-inf":
        af = ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:" + ":".join(
            f"{k}={m[v]}" for k, v in (("measured_I", "input_i"), ("measured_TP", "input_tp"), ("measured_LRA", "input_lra"), ("measured_thresh", "input_thresh"), ("offset", "target_offset")))]
    sh(["ffmpeg", "-y", "-i", "mixed.mov", "-c:v", "copy", *af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "final.mp4"], cwd=run)
    (run / "mixed.mov").unlink()

    # cover: clean frame from source, same crop/grade, cover text only
    at = sb.get("cover_source_time", shots[0][0]["source_in"] + 0.5)
    write_ass(run / "cover.ass", w, h, art, [(0, 5, "CTA", cap.get("cover_text") or hook["text"])])
    sh(["ffmpeg", "-y", "-ss", at, "-i", src, "-vf", vfilter(w, h, art, run) + ",ass=cover.ass", "-frames:v", "1", "-q:v", "2", "cover.jpg"], cwd=run)
    (run / "review.json").unlink(missing_ok=True)
    print("final.mp4 + cover.jpg rendered; next: qc")

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def qc(run, a):
    brief, an, sb, art, cap = validate(run)
    f = run / "final.mp4"
    if not f.exists(): die("render first")
    info = probe(f); v = stream(info, "video"); au = stream(info, "audio")
    dur = float(info["format"]["duration"]); w, h = SIZES[brief["platform_format"]]
    checks = []
    def add(name, ok, detail, back): checks.append({"name": name, "ok": bool(ok), "detail": str(detail), "return_to": back})
    add("resolution", (v["width"], v["height"]) == (w, h), f'{v["width"]}x{v["height"]}', "render")
    add("video_codec", v["codec_name"] == "h264", v["codec_name"], "render")
    add("audio_format", au and au["codec_name"] == "aac" and au["sample_rate"] == "48000", au and au["sample_rate"], "render")
    t = brief["duration_target_sec"]
    add("duration", abs(dur - t) <= t * 0.1 and dur <= 90.1, round(dur, 2), "storyboard")
    silent = not an["audio"]["has_audio"]
    m = loudness(f)
    if m["input_i"] == "-inf": add("loudness", silent, "silent track (add --music)", "render")
    else:
        add("loudness", abs(float(m["input_i"]) + 14) <= 1.5, m["input_i"] + " LUFS", "render")
        add("true_peak", float(m["input_tp"]) <= -0.5, m["input_tp"] + " dBTP", "render")
    err = sh(["ffmpeg", "-hide_banner", "-i", f, "-an", "-vf", "blackdetect=d=0.7", "-f", "null", "-"]).stderr
    add("no_black_gaps", "black_start" not in err, "blackdetect", "storyboard")
    speech = any(g["words"] for g in load(run, "transcript")["segments"])
    add("subtitles_present", not speech or ",Sub," in (run / "text.ass").read_text(encoding="utf-8"), f"speech={speech}", "storyboard")
    font = art["style_system"]["typography"].get("font_family") or "DejaVu Sans"
    if shutil.which("fc-list"):
        add("font_installed", font.lower() in sh(["fc-list", ":", "family"]).stdout.lower(), font, "art_director")
    add("cover_exists", (run / "cover.jpg").exists(), "cover.jpg", "render")
    step = max(dur / 16, 0.1)
    sh(["ffmpeg", "-y", "-i", f, "-vf", f"fps=1/{step},scale=270:-2,tile=4x4", "-frames:v", "1", run / "contact_final.jpg"])
    ok = all(c["ok"] for c in checks)
    save(run, "qc", {"pass": ok, "video_sha256": sha(f), "checks": checks})
    for c in checks: print("PASS" if c["ok"] else "FAIL", c["name"], c["detail"])
    if not ok: sys.exit(1)

def package(run, a):
    q = load(run, "qc"); r = load(run, "review"); cap = load(run, "caption")
    if not q["pass"]: die("QC failed")
    if q["video_sha256"] != sha(run / "final.mp4"): die("video changed after QC; run qc again")
    if r.get("pass") is not True: die("visual review (review.json) did not pass")
    out = run / "bundle"; out.mkdir(exist_ok=True)
    shutil.copy(run / "final.mp4", out); shutil.copy(run / "cover.jpg", out)
    (out / "caption.txt").write_text(cap["caption"], encoding="utf-8")
    (out / "hashtags.txt").write_text(" ".join(cap["hashtags"]), encoding="utf-8")
    save(out, "metadata", cap)
    research = load(run, "research", required=False) or {}
    save(out, "pipeline_report", {"qc": q["checks"], "review": r, "sources": research.get("sources", [])})
    print(out)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    for fn in (analyze, transcribe, check, approve, render, qc, package):
        c = s.add_parser(fn.__name__); c.add_argument("run", type=Path); c.set_defaults(fn=fn)
        if fn is analyze: c.add_argument("video")
        if fn is transcribe: c.add_argument("--model", default="large-v3"); c.add_argument("--language")
        if fn is render: c.add_argument("--music"); c.add_argument("--logo"); c.add_argument("--denoise", action="store_true")
    a = p.parse_args(); a.fn(a.run, a)
