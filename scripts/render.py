#!/usr/bin/env python3
"""Render a two-voice podcast script to an MP3, locally on CPU.

Script format (plain text):

    # title: Package relay in the mempool
    # say: nLockTime = n lock time
    # say: kvB = kilo virtual bytes
    HOST: First turn. Can span
    several lines.
    EXPERT: The answer.
    ---
    HOST: A line with only --- marks a segment break (a longer pause).

Header lines start with "#". "# say: TERM = SPOKEN FORM" replaces TERM with the
spoken form before synthesis, so the script stays readable.

Usage:
    render.py SCRIPT --check [--target-minutes N]    lint + length estimate, no audio
    render.py SCRIPT -o OUT.mp3 [--target-minutes N] render
    render.py --audition VOICE[,VOICE...] -o DIR     short clip per voice
    render.py --selftest                             download models, smoke test
"""
import argparse
import difflib
import hashlib
import json
import re
import sys
import time
from pathlib import Path

DEFAULT_VOICES = {"HOST": "alba", "EXPERT": "eponine"}
# Measured with the default voices: about 180 words per minute while speaking.
SPEECH_WPM = 180
GAP_TURN = 0.40       # pause between turns, seconds
GAP_SHORT = 0.25      # before a short reaction (a few words)
GAP_SEGMENT = 1.0     # at a --- segment break
VERIFY_THRESHOLD = 0.85
MAX_ATTEMPTS = 3
TARGET_RMS = 0.08     # about -22 dBFS, both voices are levelled to this
MAX_TURN_WORDS = 130
MAX_SENTENCE_WORDS = 40

SPEAKER_RE = re.compile(r"^(HOST|EXPERT)\s*:\s*(.*)$")
HEADER_RE = re.compile(r"^#\s*([A-Za-z_ ]+?)\s*:\s*(.*)$")


# ---------------------------------------------------------------- parsing

def parse_script(path):
    meta = {"title": Path(path).stem, "voices": dict(DEFAULT_VOICES), "say": []}
    items, errors = [], []
    current = None
    for n, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            m = HEADER_RE.match(line)
            if not m:
                continue  # plain comment
            key, val = m.group(1).strip().lower(), m.group(2).strip()
            if key == "title":
                meta["title"] = val
            elif key == "say":
                if "=" not in val:
                    errors.append(f"line {n}: '# say:' needs 'TERM = SPOKEN FORM'")
                    continue
                term, spoken = (s.strip() for s in val.split("=", 1))
                if term and spoken:
                    meta["say"].append((term, spoken))
            elif key in ("host voice", "host_voice"):
                meta["voices"]["HOST"] = val
            elif key in ("expert voice", "expert_voice"):
                meta["voices"]["EXPERT"] = val
            continue
        if re.fullmatch(r"-{3,}", line):
            items.append({"kind": "break"})
            current = None
            continue
        m = SPEAKER_RE.match(line)
        if m:
            current = {"kind": "turn", "speaker": m.group(1), "text": m.group(2).strip(), "line": n}
            items.append(current)
        elif current is not None:
            current["text"] = (current["text"] + " " + line).strip()
        else:
            errors.append(f"line {n}: text before any 'HOST:' or 'EXPERT:' label: {line[:60]!r}")
    meta["say"].sort(key=lambda p: -len(p[0]))
    for it in items:
        if it["kind"] == "turn":
            it["spoken"] = apply_lexicon(it["text"], meta["say"])
            if not it["spoken"]:
                errors.append(f"line {it['line']}: empty turn")
    return meta, items, errors


def apply_lexicon(text, say):
    for term, spoken in say:
        text = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(term) + r"(?![A-Za-z0-9_])", spoken, text)
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------- lint

LINT_RULES = [
    (re.compile(r"https?://\S+|www\.\S+"), "URL: never read aloud; name the site or say 'linked in the notes'"),
    (re.compile(r"\w+_\w+"), "snake_case: gets garbled; write the words apart or add '# say:'"),
    (re.compile(r"\w+\.\w+"), "dotted name or decimal: write it in words ('zero point two', 'main dot rs')"),
    (re.compile(r"\d[\d,]*"), "digits: write numbers in words ('twenty-five', 'two fifty-six')"),
    (re.compile(r"[`=<>{}\[\]|\\/*^~@#$%&+()]"), "symbol: say it in words or drop it"),
    (re.compile(r"\w+(?:--?\w+){3,}"), "long hyphenated compound: split it up"),
]


def lint(items):
    warnings = []
    for i, it in enumerate(items):
        if it["kind"] != "turn":
            continue
        text, where = it["spoken"], f"line {it['line']} ({it['speaker']})"
        seen = set()
        rest = text
        for rx, msg in LINT_RULES:
            for m in rx.finditer(rest):
                key = (msg, m.group(0))
                if key not in seen:
                    seen.add(key)
                    warnings.append(f"{where}: {m.group(0)!r} - {msg}")
            rest = rx.sub(" ", rest)  # report each problem once, under its most specific rule
        words = len(text.split())
        if words > MAX_TURN_WORDS:
            warnings.append(f"{where}: turn has {words} words - split it with a question or reaction (max about {MAX_TURN_WORDS})")
        for s in re.split(r"(?<=[.!?])\s+", text):
            if len(s.split()) > MAX_SENTENCE_WORDS:
                warnings.append(f"{where}: sentence with {len(s.split())} words is hard to follow by ear: {s[:50]!r}...")
    for a, b in zip(items, items[1:]):
        if a["kind"] == b["kind"] == "turn" and a["speaker"] == b["speaker"]:
            warnings.append(f"line {b['line']}: two {b['speaker']} turns in a row - merge them or add a reaction")
    return warnings


def gap_after(items, i):
    """Pause to insert after item i (a turn)."""
    if i + 1 >= len(items):
        return 0.6
    nxt = items[i + 1]
    if nxt["kind"] == "break":
        return GAP_SEGMENT
    return GAP_SHORT if len(nxt["spoken"].split()) <= 6 else GAP_TURN


def estimate_minutes(items):
    secs = 0.0
    for i, it in enumerate(items):
        if it["kind"] == "turn":
            secs += len(it["spoken"].split()) / SPEECH_WPM * 60 + gap_after(items, i)
    return secs / 60


def length_verdict(minutes, target):
    if not target:
        return ""
    dev = (minutes - target) / target
    words = round(abs(minutes - target) * SPEECH_WPM * 0.93)
    if abs(dev) <= 0.15:
        return f"within range of the {target:g} min target"
    return (f"{abs(dev):.0%} {'over' if dev > 0 else 'under'} the {target:g} min target - "
            f"{'cut' if dev > 0 else 'add'} about {words} words")


# ---------------------------------------------------------------- audio

NUMBER_WORDS = set("""zero oh one two three four five six seven eight nine ten eleven twelve thirteen
fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty
ninety hundred thousand million billion trillion point percent dollar dollars half first second
third""".split())


def normalize_for_compare(text):
    """Letters only, numbers removed: the transcriber writes '25', the script 'twenty-five'."""
    words = re.findall(r"[a-z']+", re.sub(r"[-–—]", " ", text.lower()))
    return "".join(w.replace("'", "") for w in words if w not in NUMBER_WORDS)


def similarity(script_text, heard_text):
    a, b = normalize_for_compare(script_text), normalize_for_compare(heard_text)
    if not a:
        return 1.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


class Engine:
    def __init__(self, verify=True):
        import torch
        from pocket_tts import TTSModel
        self.torch = torch
        self.model = TTSModel.load_model()
        self.sr = self.model.sample_rate
        self.voice_states = {}
        self.whisper = None
        if verify:
            from faster_whisper import WhisperModel
            self.whisper = WhisperModel("small.en", device="cpu", compute_type="int8")

    def voice(self, name):
        if name not in self.voice_states:
            self.voice_states[name] = self.model.get_state_for_audio_prompt(name)
        return self.voice_states[name]

    def speak(self, voice, text, seed):
        import numpy as np
        self.torch.manual_seed(seed)
        audio = self.model.generate_audio(self.voice(voice), text).numpy()
        return np.asarray(audio, dtype=np.float32).reshape(-1)

    def transcribe(self, audio):
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(16000, self.sr)
        mono16k = resample_poly(audio, 16000 // g, self.sr // g).astype("float32")
        segments, _ = self.whisper.transcribe(mono16k, beam_size=5, language="en")
        return " ".join(s.text.strip() for s in segments)


def trim_silence(audio, sr, threshold=0.01, pad=0.04):
    import numpy as np
    loud = np.flatnonzero(np.abs(audio) > threshold)
    if loud.size == 0:
        return audio
    a = max(0, loud[0] - int(pad * sr))
    b = min(len(audio), loud[-1] + int(pad * sr))
    return audio[a:b]


def level(audio, sr):
    import numpy as np
    active = audio[np.abs(audio) > 0.02]
    if active.size < sr // 10:
        return audio
    gain = float(np.clip(TARGET_RMS / (np.sqrt(np.mean(active ** 2)) + 1e-9), 0.25, 4.0))
    out = audio * gain
    fade = int(0.008 * sr)
    if len(out) > 2 * fade:
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        out[:fade] *= ramp
        out[-fade:] *= ramp[::-1]
    return out


def render_turn(engine, voice, text, cache_dir, verify):
    """Returns (audio, score, heard, attempts). Cached by voice + text."""
    import numpy as np
    import soundfile as sf
    key = hashlib.sha1(f"{voice}\n{text}".encode()).hexdigest()[:16]
    wav, info = cache_dir / f"{key}.wav", cache_dir / f"{key}.json"
    if wav.exists() and info.exists():
        d = json.loads(info.read_text())
        if d.get("verified") or not verify:
            audio, _ = sf.read(wav, dtype="float32")
            return audio, d.get("score"), d.get("heard", ""), 0
    best = None
    attempts = 0
    for attempt in range(MAX_ATTEMPTS if verify else 1):
        attempts += 1
        audio = engine.speak(voice, text, seed=int(key[:8], 16) % 100000 + attempt)
        audio = level(trim_silence(audio, engine.sr), engine.sr)
        score, heard = None, ""
        if verify:
            heard = engine.transcribe(audio)
            score = similarity(text, heard)
        if best is None or (score or 0) > (best[1] or 0):
            best = (audio, score, heard)
        if not verify or score >= VERIFY_THRESHOLD:
            break
    audio, score, heard = best
    sf.write(wav, audio, engine.sr)
    info.write_text(json.dumps({"voice": voice, "text": text, "score": score, "heard": heard, "verified": verify}))
    return audio, score, heard, attempts


def write_mp3(path, audio, sr, title):
    import numpy as np
    import soundfile as sf
    peak = float(np.abs(audio).max()) or 1.0
    if peak > 0.89:
        audio = audio * (0.89 / peak)
    sf.write(str(path), audio, sr, format="MP3", subtype="MPEG_LAYER_III",
             compression_level=0.2, bitrate_mode="VARIABLE")
    try:
        from mutagen.easyid3 import EasyID3
        from mutagen.mp3 import MP3
        f = MP3(str(path), ID3=EasyID3)
        if f.tags is None:
            f.add_tags()
        f["title"], f["genre"] = title, "Podcast"
        f.save()
    except Exception as e:  # tags are a nicety, never fail the render for them
        print(f"note: could not write MP3 tags ({e})")


def fmt(seconds):
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


# ---------------------------------------------------------------- commands

def cmd_check(meta, items, errors, target):
    warnings = lint(items)
    turns = [it for it in items if it["kind"] == "turn"]
    words = sum(len(t["spoken"].split()) for t in turns)
    minutes = estimate_minutes(items)
    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("WARNING", w)
    by = {s: sum(len(t["spoken"].split()) for t in turns if t["speaker"] == s) for s in ("HOST", "EXPERT")}
    print(f"\ntitle: {meta['title']}")
    print(f"turns: {len(turns)}   words: {words} (host {by['HOST']}, expert {by['EXPERT']})   "
          f"segments: {1 + sum(1 for it in items if it['kind'] == 'break')}")
    print(f"estimated length: {fmt(minutes * 60)} min  {length_verdict(minutes, target)}")
    print(f"result: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


def cmd_render(meta, items, errors, args):
    import numpy as np
    if errors:
        for e in errors:
            print("ERROR  ", e)
        return 1
    out = Path(args.output)
    cache = Path(args.work) if args.work else out.with_suffix(".work")
    cache.mkdir(parents=True, exist_ok=True)
    verify = not args.no_verify
    t0 = time.time()
    print("loading models...", flush=True)
    engine = Engine(verify=verify)
    turns = [it for it in items if it["kind"] == "turn"]
    pieces, flagged, chapters, pos = [], [], [], 0.0
    n = 0
    for i, it in enumerate(items):
        if it["kind"] == "break":
            continue
        n += 1
        if i == 0 or items[i - 1]["kind"] == "break":
            chapters.append(pos)
        voice = meta["voices"][it["speaker"]]
        audio, score, heard, attempts = render_turn(engine, voice, it["spoken"], cache, verify)
        note = "cached" if attempts == 0 else f"{attempts} attempt{'s' if attempts > 1 else ''}"
        mark = ""
        if verify and score is not None and score < VERIFY_THRESHOLD:
            mark = "  << CHECK"
            flagged.append({"line": it["line"], "speaker": it["speaker"], "score": round(score, 2),
                            "script": it["spoken"], "heard": heard})
        print(f"[{n}/{len(turns)}] {it['speaker']:6} {len(audio) / engine.sr:5.1f}s  "
              f"{'' if score is None else f'match {score:.2f}  '}{note}{mark}", flush=True)
        gap = np.zeros(int(gap_after(items, i) * engine.sr), dtype=np.float32)
        pieces += [audio, gap]
        pos += (len(audio) + len(gap)) / engine.sr
    full = np.concatenate(pieces)
    write_mp3(out, full, engine.sr, meta["title"])
    minutes = len(full) / engine.sr / 60
    print(f"\nwrote {out}  length {fmt(minutes * 60)} min  {length_verdict(minutes, args.target_minutes)}")
    print("segment starts: " + ", ".join(fmt(c) for c in chapters))
    print(f"render time: {fmt(time.time() - t0)} min")
    if flagged:
        print(f"\n{len(flagged)} turn(s) may be mispronounced or incomplete. Compare, fix the script text "
              f"(respell, shorten, add '# say:'), and render again - unchanged turns are reused:")
        for f in flagged:
            print(f"\n  line {f['line']} {f['speaker']} (match {f['score']})\n    script: {f['script']}\n    heard:  {f['heard']}")
    elif verify:
        print("all turns passed the transcription check")
    return 0


def cmd_audition(args):
    import numpy as np
    out = Path(args.output or "auditions")
    out.mkdir(parents=True, exist_ok=True)
    engine = Engine(verify=False)
    q = "So the node looks at each transaction on its own, and that's the weakness?"
    a = ("Exactly. The fix is to evaluate them together. There's a new function that computes one "
         "combined fee rate for the whole group, and that's the number the node compares against its minimum.")
    host = level(trim_silence(engine.speak(DEFAULT_VOICES["HOST"], q, 1), engine.sr), engine.sr)
    gap = np.zeros(int(GAP_TURN * engine.sr), dtype=np.float32)
    for v in args.audition.split(","):
        v = v.strip()
        x = level(trim_silence(engine.speak(v, a, 1), engine.sr), engine.sr)
        p = out / f"{Path(v).stem}.mp3"
        write_mp3(p, np.concatenate([host, gap, x]), engine.sr, f"Voice audition: {v}")
        print("wrote", p)
    return 0


def cmd_selftest():
    import tempfile
    engine = Engine(verify=True)
    text = "This is a short test of the podcast voices."
    for role, v in DEFAULT_VOICES.items():
        audio = engine.speak(v, text, 1)
        score = similarity(text, engine.transcribe(audio))
        print(f"{role} voice {v}: {len(audio) / engine.sr:.1f}s, match {score:.2f}")
        if score < 0.8:
            print("self-test failed: speech did not transcribe back correctly")
            return 1
    with tempfile.TemporaryDirectory() as d:
        write_mp3(Path(d) / "t.mp3", audio, engine.sr, "self-test")
    print("self-test ok")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script", nargs="?")
    ap.add_argument("-o", "--output")
    ap.add_argument("--check", action="store_true", help="lint and estimate length only")
    ap.add_argument("--target-minutes", type=float)
    ap.add_argument("--host-voice")
    ap.add_argument("--expert-voice")
    ap.add_argument("--work", help="cache directory for rendered turns (default: OUT.work)")
    ap.add_argument("--no-verify", action="store_true", help="skip the transcription check (faster)")
    ap.add_argument("--audition", metavar="VOICES", help="comma-separated voices; writes one clip each")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return cmd_selftest()
    if args.audition:
        return cmd_audition(args)
    if not args.script:
        ap.error("SCRIPT is required")
    meta, items, errors = parse_script(args.script)
    if args.host_voice:
        meta["voices"]["HOST"] = args.host_voice
    if args.expert_voice:
        meta["voices"]["EXPERT"] = args.expert_voice
    if not any(it["kind"] == "turn" for it in items):
        errors.append("no 'HOST:' / 'EXPERT:' turns found")
    if args.check:
        return cmd_check(meta, items, errors, args.target_minutes)
    if not args.output:
        ap.error("-o OUT.mp3 is required to render")
    return cmd_render(meta, items, errors, args)


if __name__ == "__main__":
    sys.exit(main())
