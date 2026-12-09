#!/usr/bin/env python3
"""AI voice generator for story mode.

Turns every line of a storyboard (narrator, each character, poll replies and the ending
question) into a real audio clip and returns them as `voiceClips` for story.html. Baked clips
play in sync with the words and, unlike live browser speech, they are captured when the
animation is recorded to video.

Engines ("providers"):
  elevenlabs  ElevenLabs cloud voices. Most natural and expressive. Needs an API key and uses credits.
  piper       Piper neural voices. Free, runs offline. Needs `pip install piper-tts`; voice models
              (~60 MB each) are downloaded once from Hugging Face.
  system      Voices already on the computer: macOS `say`, Windows SAPI, Linux espeak-ng/espeak.

Only the Python standard library is required (plus piper-tts for the Piper engine).
Clips are cached on disk, so re-generating unchanged lines costs nothing.
"""
import base64
import hashlib
import json
import os
import pathlib
import platform
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
import wave

ELEVEN_API = "https://api.elevenlabs.io"
ELEVEN_DEFAULT_MODEL = "eleven_multilingual_v2"
PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
# A small curated set of English Piper voices (name, gender, label). Any other Piper voice name works too.
PIPER_VOICES = [
    ("en_US-lessac-medium", "f", "Lessac (US)"), ("en_US-amy-medium", "f", "Amy (US)"),
    ("en_US-kristin-medium", "f", "Kristin (US)"), ("en_US-hfc_female-medium", "f", "HFC female (US)"),
    ("en_GB-jenny_dioco-medium", "f", "Jenny (UK)"), ("en_GB-cori-high", "f", "Cori (UK)"),
    ("en_US-ryan-high", "m", "Ryan (US)"), ("en_US-joe-medium", "m", "Joe (US)"),
    ("en_US-hfc_male-medium", "m", "HFC male (US)"), ("en_US-kusal-medium", "m", "Kusal (US)"),
    ("en_GB-alan-medium", "m", "Alan (UK)"), ("en_GB-northern_english_male-medium", "m", "Northern English male (UK)"),
]
MAC_FEMALE = re.compile(r"samantha|victoria|karen|moira|tessa|fiona|allison|ava|susan|kate|serena|veena|zoe|nicky|kathy|princess|vicki|agnes|flo|sandy|shelley|grandma", re.I)
MAC_MALE = re.compile(r"alex|daniel|fred|tom|oliver|aaron|arthur|gordon|lee|rishi|bruce|junior|ralph|eddy|reed|rocko|grandpa|evan|nathan", re.I)
MAC_NOVELTY = re.compile(r"albert|bad news|bahh|bells|boing|bubbles|cellos|good news|jester|organ|superstar|trinoids|whisper|wobble|zarvox|hysterical|deranged", re.I)
# narration verbs → ElevenLabs v3 audio tags (only sent to models that understand tags)
EMOTION_TAGS = {"whisper": "whispers", "shout": "shouting", "laugh": "laughs", "cry": "crying", "sigh": "sighs",
                "excited": "excited", "sad": "sad", "angry": "angry", "scream": "shouting", "giggle": "laughs"}


class VoiceError(Exception):
    pass


# ----------------------------------------------------------------------------- helpers
def _words(text):
    return [m.start() for m in re.finditer(r"\S+", text)]


def story_lines(story):
    """Every spoken (who, text, emotion) in a storyboard, de-duplicated, in order."""
    out, seen = [], set()

    def add(who, text, emo=None):
        text = (text or "").strip()
        if text and (who, text) not in seen:
            seen.add((who, text))
            out.append((who, text, emo))

    for sc in story.get("scenes") or []:
        for ln in sc.get("lines") or []:
            if isinstance(ln, str):
                add("narrator", ln)
            elif isinstance(ln, dict):
                add(ln.get("who") or "narrator", ln.get("text"), ln.get("emotion"))
        poll = sc.get("poll") or {}
        for r in (poll.get("responses") or {}).values():
            add("narrator", r)
    end = story.get("ending") or {}
    add("narrator", end.get("question") or "What will you take away from this story?")
    return out


def _cache_key(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:32]


def _http(url, data=None, headers=None, method=None, timeout=90):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        try:
            j = json.loads(body)
            d = j.get("detail")
            body = (d.get("message") if isinstance(d, dict) else d) or j.get("message") or body
        except ValueError:
            pass
        raise VoiceError(f"{e.code}: {body}") from None
    except urllib.error.URLError as e:
        raise VoiceError(f"Network error: {e.reason}") from None


def _wav_duration(data):
    import io
    with wave.open(io.BytesIO(data)) as w:
        return w.getnframes() / float(w.getframerate())


def _maybe_compress(wav_bytes):
    """WAV → MP3 when ffmpeg is available (about 10× smaller); otherwise keep the WAV."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return wav_bytes, "audio/wav"
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "a.wav"), os.path.join(d, "a.mp3")
        pathlib.Path(src).write_bytes(wav_bytes)
        r = subprocess.run([ff, "-loglevel", "error", "-y", "-i", src, "-ac", "1", "-b:a", "64k", dst], capture_output=True)
        if r.returncode == 0 and os.path.exists(dst):
            return pathlib.Path(dst).read_bytes(), "audio/mpeg"
    return wav_bytes, "audio/wav"


# ----------------------------------------------------------------------------- ElevenLabs
def eleven_headers(key):
    if not key:
        raise VoiceError("Add your ElevenLabs API key first (Voice studio → ElevenLabs).")
    return {"xi-api-key": key, "Accept": "application/json"}


def eleven_voices(key):
    data, _ = _http(f"{ELEVEN_API}/v1/voices", headers=eleven_headers(key))
    out = []
    for v in json.loads(data).get("voices", []):
        lab = v.get("labels") or {}
        g = (lab.get("gender") or "").lower()
        out.append({"id": v.get("voice_id"), "name": v.get("name"), "gender": "f" if g.startswith("f") else "m" if g.startswith("m") else "?",
                    "age": lab.get("age") or "", "accent": lab.get("accent") or "", "desc": lab.get("description") or lab.get("use_case") or v.get("category") or "",
                    "preview": v.get("preview_url")})
    return out


def eleven_models(key):
    data, _ = _http(f"{ELEVEN_API}/v1/models", headers=eleven_headers(key))
    return [{"id": m.get("model_id"), "name": m.get("name") or m.get("model_id")} for m in json.loads(data)
            if m.get("can_do_text_to_speech", True)]


def eleven_usage(key):
    data, _ = _http(f"{ELEVEN_API}/v1/user/subscription", headers=eleven_headers(key))
    j = json.loads(data)
    return {"used": j.get("character_count"), "limit": j.get("character_limit"), "tier": j.get("tier")}


def eleven_tts(key, voice_id, text, model, settings, emotion=None):
    """Returns (mp3 bytes, word start times or None)."""
    prefix = ""
    if emotion and "v3" in (model or ""):
        tag = EMOTION_TAGS.get(emotion, emotion)
        prefix = f"[{tag}] "
    s = settings or {}
    vs = {k: float(s[k]) for k in ("stability", "similarity_boost", "style", "speed") if s.get(k) is not None}
    vs["use_speaker_boost"] = bool(s.get("use_speaker_boost", True))
    body = json.dumps({"text": prefix + text, "model_id": model or ELEVEN_DEFAULT_MODEL, "voice_settings": vs}).encode()
    hdr = {**eleven_headers(key), "Content-Type": "application/json"}
    try:  # with-timestamps gives exact word timing
        data, _ = _http(f"{ELEVEN_API}/v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128", data=body, headers=hdr, method="POST")
        j = json.loads(data)
        audio = base64.b64decode(j["audio_base64"])
        al = j.get("alignment") or j.get("normalized_alignment") or {}
        chars, starts = al.get("characters") or [], al.get("character_start_times_seconds") or []
        times = None
        if chars and len(chars) == len(starts):
            joined = "".join(chars)
            off = len(prefix) if prefix and joined.startswith(prefix) else 0
            chars, starts = chars[off:], starts[off:]
            if "".join(chars).strip() == text.strip():
                times = [starts[i] if i < len(starts) else starts[-1] for i in _words("".join(chars))]
        return audio, times
    except (KeyError, ValueError, VoiceError) as e:
        if isinstance(e, VoiceError) and str(e)[:3] in ("401", "402", "403", "429"):
            raise
    hdr["Accept"] = "audio/mpeg"
    data, _ = _http(f"{ELEVEN_API}/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128", data=body, headers=hdr, method="POST")
    return data, None


# ----------------------------------------------------------------------------- Piper
def _piper_module():
    for name in ("piper_tts", "piper"):
        try:
            return __import__(name)
        except ImportError:
            continue
    return None


def piper_available():
    return _piper_module() is not None


def piper_voices(model_dir):
    have = {p.name[:-5] for p in pathlib.Path(model_dir).glob("*.onnx")} if model_dir and pathlib.Path(model_dir).exists() else set()
    out = [{"id": n, "name": lab, "gender": g, "desc": "downloaded" if n in have else "downloads once (~60 MB)"} for n, g, lab in PIPER_VOICES]
    out += [{"id": n, "name": n, "gender": "?", "desc": "downloaded"} for n in sorted(have - {v[0] for v in PIPER_VOICES})]
    return out


def piper_model(name, model_dir):
    if not re.fullmatch(r"[a-z]{2}_[A-Z]{2}-[A-Za-z0-9_]+-(x_low|low|medium|high)", name or ""):
        raise VoiceError(f"Not a Piper voice name: {name!r}")
    d = pathlib.Path(model_dir)
    d.mkdir(parents=True, exist_ok=True)
    onnx = d / f"{name}.onnx"
    if not (onnx.exists() and (d / f"{name}.onnx.json").exists()):
        loc, rest = name.split("-", 1)
        speaker, quality = rest.rsplit("-", 1)
        base = f"{PIPER_BASE}/{loc.split('_')[0]}/{loc}/{speaker}/{quality}/{name}"
        for ext in (".onnx.json", ".onnx"):
            data, _ = _http(base + ext + "?download=true", timeout=600)
            tmp = d / (name + ext + ".part")
            tmp.write_bytes(data)
            tmp.replace(d / (name + ext))
    return onnx


_PIPER_CACHE = {}


def piper_tts(name, text, model_dir, speed=1.0):
    mod = _piper_module()
    if not mod:
        raise VoiceError("Piper isn't installed. Run:  pip install piper-tts   then restart the dashboard.")
    path = str(piper_model(name, model_dir))
    voice = _PIPER_CACHE.get(path)
    if voice is None:
        voice = _PIPER_CACHE[path] = mod.PiperVoice.load(path)
    import io
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        kw = {}
        SC = getattr(mod, "SynthesisConfig", None)
        if SC is not None:
            kw["syn_config"] = SC(length_scale=1.0 / max(0.5, min(2.0, speed or 1.0)))
        if hasattr(voice, "synthesize_wav"):
            voice.synthesize_wav(text, wf, **kw)
        else:  # older piper-tts (<1.3)
            voice.synthesize(text, wf, length_scale=1.0 / max(0.5, min(2.0, speed or 1.0)))
    return buf.getvalue()


# ----------------------------------------------------------------------------- system voices
def system_engine():
    sysname = platform.system()
    if sysname == "Darwin" and shutil.which("say"):
        return "say"
    if sysname == "Windows" and (shutil.which("powershell") or shutil.which("pwsh")):
        return "sapi"
    for exe in ("espeak-ng", "espeak"):
        if shutil.which(exe):
            return exe
    return None


def system_voices():
    eng = system_engine()
    out = []
    if eng == "say":
        r = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            m = re.match(r"^(.+?)\s{2,}([a-z]{2}[_-][A-Z]{2})\s", line)
            if not m or not m.group(2).startswith("en") or MAC_NOVELTY.search(m.group(1)):
                continue
            n = m.group(1).strip()
            out.append({"id": n, "name": f"{n} ({m.group(2)})", "gender": "f" if MAC_FEMALE.search(n) else "m" if MAC_MALE.search(n) else "?"})
    elif eng == "sapi":
        ps = shutil.which("powershell") or shutil.which("pwsh")
        cmd = ("Add-Type -AssemblyName System.Speech;$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
               "$s.GetInstalledVoices()|%{$v=$_.VoiceInfo;$v.Name+'|'+$v.Gender+'|'+$v.Culture}")
        r = subprocess.run([ps, "-NoProfile", "-Command", cmd], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            p = line.strip().split("|")
            if len(p) == 3:
                out.append({"id": p[0], "name": f"{p[0]} ({p[2]})", "gender": "f" if p[1].lower().startswith("f") else "m"})
    elif eng:
        for g, n in (("m", "m3"), ("f", "f3"), ("m", "m1"), ("f", "f2"), ("m", "m7"), ("f", "f4"), ("m", "m5"), ("f", "f5")):
            out.append({"id": f"en-us+{n}", "name": f"eSpeak {'male' if g == 'm' else 'female'} {n[1:]}", "gender": g})
    return out


def system_tts(voice, text, speed=1.0, pitch=None):
    eng = system_engine()
    if not eng:
        raise VoiceError("No system voice engine found (macOS say, Windows speech or espeak-ng).")
    with tempfile.TemporaryDirectory() as d:
        out, txt = os.path.join(d, "o.wav"), os.path.join(d, "t.txt")
        pathlib.Path(txt).write_text(text, encoding="utf-8")
        if eng == "say":
            cmd = ["say", "-r", str(int(175 * speed)), "-o", out, "--data-format=LEI16@22050", "-f", txt]
            if voice:
                cmd[1:1] = ["-v", voice]
        elif eng == "sapi":
            ps = shutil.which("powershell") or shutil.which("pwsh")
            job = os.path.join(d, "j.json")
            pathlib.Path(job).write_text(json.dumps({"voice": voice or "", "rate": max(-10, min(10, round((speed - 1) * 10))), "text": text, "out": out}), encoding="utf-8")
            script = ("Add-Type -AssemblyName System.Speech;$j=Get-Content -Raw -Encoding UTF8 $args[0]|ConvertFrom-Json;"
                      "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;if($j.voice){$s.SelectVoice($j.voice)};"
                      "$s.Rate=[int]$j.rate;$s.SetOutputToWaveFile($j.out);$s.Speak($j.text);$s.Dispose()")
            sp = os.path.join(d, "s.ps1")
            pathlib.Path(sp).write_text(script, encoding="utf-8")
            cmd = [ps, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", sp, job]
        else:
            cmd = [eng, "-v", voice or "en-us", "-s", str(int(165 * speed)), "-w", out, "-f", txt]
            if pitch is not None:
                cmd[1:1] = ["-p", str(int(pitch))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(out):
            raise VoiceError(f"System voice failed: {(r.stderr or r.stdout).strip()[:200]}")
        return pathlib.Path(out).read_bytes()


# ----------------------------------------------------------------------------- casting + baking
def status(opts=None, piper_dir=None):
    opts = opts or {}
    return {"system": {"ok": bool(system_engine()), "engine": system_engine()},
            "piper": {"ok": piper_available(), "voices": [v["id"] for v in piper_voices(piper_dir) if v["desc"] == "downloaded"]},
            "elevenlabs": {"ok": bool(opts.get("elevenlabs_key"))}}


def list_voices(provider, opts, piper_dir=None):
    if provider == "elevenlabs":
        return eleven_voices(opts.get("elevenlabs_key"))
    if provider == "piper":
        return piper_voices(piper_dir)
    if provider == "system":
        return system_voices()
    raise VoiceError(f"Unknown voice engine: {provider}")


def cast_voices(story, voices, chosen=None):
    """Pick a distinct, gender-matched voice for the narrator and every character (unless chosen)."""
    chosen = {k: v for k, v in (chosen or {}).items() if v}
    if not voices:
        return chosen
    used = set(chosen.values())
    chars = story.get("characters") or {}

    def pick(g, age=""):
        pools = [v for v in voices if v["gender"] == g and v["id"] not in used]
        if age == "old":
            pools = [v for v in pools if "old" in (v.get("age") or "")] or pools
        if age == "kid":
            pools = [v for v in pools if "young" in (v.get("age") or "")] or pools
        for pool in (pools, [v for v in voices if v["id"] not in used], [v for v in voices if v["gender"] == g], voices):
            if pool:
                return pool[0]["id"]

    res = dict(chosen)
    for cid, c in chars.items():  # characters first: they need gender-matched voices most
        if cid not in res:
            res[cid] = pick(c.get("gender") or "m", c.get("age") or "")
            used.add(res[cid])
    if "narrator" not in res:
        nar = (story.get("narrator") or {}).get("gender") or ("f" if any(c.get("gender") == "m" for c in chars.values()) else "m")
        res["narrator"] = pick(nar)
    return {"narrator": res.pop("narrator"), **res}


def synth_cached(provider, vid, text, opts, cache_dir, piper_dir=None, emotion=None, rate=1.0, pitch=None):
    """Synthesize one line (or return it from the disk cache). Returns (audio bytes, meta {mime, w}, characters billed)."""
    cache = pathlib.Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    model = opts.get("model") or ELEVEN_DEFAULT_MODEL
    settings = dict(opts.get("settings") or {})
    eleven = provider == "elevenlabs"
    ckey = _cache_key(provider, vid, model if eleven else "", settings if eleven else "", round(rate, 3), pitch, emotion or "", text)
    meta_f, audio_f = cache / f"{ckey}.json", cache / f"{ckey}.bin"
    if meta_f.exists() and audio_f.exists():
        return audio_f.read_bytes(), json.loads(meta_f.read_text()), 0
    times, mime, billed = None, "audio/mpeg", 0
    if eleven:
        settings["speed"] = max(0.7, min(1.2, float(settings.get("speed") or 1.0) * rate))
        audio, times = eleven_tts(opts.get("elevenlabs_key"), vid, text, model, settings, emotion)
        billed = len(text)
    elif provider == "piper":
        audio, mime = _maybe_compress(piper_tts(vid, text, piper_dir, rate))
    elif provider == "system":
        audio, mime = _maybe_compress(system_tts(vid, text, rate, pitch))
    else:
        raise VoiceError(f"Unknown voice engine: {provider}")
    meta = {"mime": mime, "w": times}
    audio_f.write_bytes(audio)
    meta_f.write_text(json.dumps(meta))
    return audio, meta, billed


def bake(story, opts, cache_dir, piper_dir=None, progress=None, workers=3):
    """opts: provider, voices {who: id}, model, settings {stability, similarity_boost, style, speed}, speed, elevenlabs_key."""
    from concurrent.futures import ThreadPoolExecutor
    provider = opts.get("provider")
    if provider not in ("elevenlabs", "piper", "system"):
        raise VoiceError("Choose a voice engine: elevenlabs, piper or system.")
    lines = story_lines(story)
    casting = cast_voices(story, list_voices(provider, opts, piper_dir), opts.get("voices"))
    chars = story.get("characters") or {}
    speed = float(opts.get("speed") or 1.0)
    done = [0]

    def one(item):
        who, text, emo = item
        c = chars.get(who) or {}
        age_rate = 0.92 if c.get("age") == "old" else 1.06 if c.get("age") == "kid" else 1.0
        pitch = {"kid": 75, "old": 35}.get(c.get("age")) if provider == "system" else None
        res = synth_cached(provider, casting.get(who) or casting.get("narrator"), text, opts, cache_dir, piper_dir, emo, speed * age_rate, pitch)
        done[0] += 1
        if progress:
            progress(done[0], len(lines))
        return res

    # Piper/system run locally (one at a time); ElevenLabs requests run a few in parallel.
    with ThreadPoolExecutor(max_workers=workers if provider == "elevenlabs" else 1) as ex:
        results = list(ex.map(one, lines))
    clips, billed = {}, 0
    for (who, text, _), (audio, meta, b) in zip(lines, results):
        billed += b
        clips[f"{who}|{text}"] = {"a": f"data:{meta['mime']};base64," + base64.b64encode(audio).decode(), **({"w": meta["w"]} if meta.get("w") else {})}
    return {"clips": clips, "casting": casting, "lines": len(lines), "characters_sent": billed}


if __name__ == "__main__":  # quick manual check:  python3 voices.py story.json system
    import sys
    sb = json.loads(pathlib.Path(sys.argv[1]).read_text())
    res = bake(sb, {"provider": sys.argv[2] if len(sys.argv) > 2 else "system", "elevenlabs_key": os.environ.get("ELEVENLABS_API_KEY")},
               pathlib.Path(tempfile.gettempdir()) / "pta-voice-cache", pathlib.Path.home() / ".cache" / "piper-voices",
               progress=lambda i, n: print(f"\r{i}/{n}", end=""))
    print("\n", json.dumps(res["casting"], indent=1), res["lines"], "lines")
