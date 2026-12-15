"""Stereo 48 kHz event mix. Frame timing, voice priority and reproducible cue rotation."""

from media import *
import hashlib, re, wave
import numpy as np

SR = 48000
BANK = {
    "click": ["Crisp Mouse Click", "Single Mouse Click", "Mouse Click"],
    "typing": [
        "Fast Keyboard Typing",
        "Mechanical Keyboard Typing",
        "Rapid Keyboard Typing",
    ],
    "success": [
        "Soft UI Notification",
        "Success Chime Ding",
        "Ascending UI Chime",
        "Soft Synth Chime",
    ],
    "paper": ["Paper Page Flip", "Paper Crumple Crinkle", "Paper Tear"],
    "slide": ["Soft Air Swish", "Soft Air Whoosh", "Fast Air Whoosh"],
    "message": ["Chat Message Pop", "Crisp Single Pop", "Soft Bubble Pop"],
    "error": ["Wrong Answer Buzzer"],
    "tap": ["Snappy Wood Tap", "Crisp Finger Snap"],
}
TARGET = {
    "click": -24,
    "typing": -30,
    "success": -23,
    "paper": -27,
    "slide": -31,
    "message": -26,
    "error": -28,
    "tap": -27,
}


def decode(path, start=0, seconds=None):
    # Decode before seeking because input seeks on some PCM WAV files land at the wrong sample.
    opts = ["-i", path]
    if start:
        opts += ["-ss", start]
    if seconds is not None:
        opts += ["-t", seconds]
    return (
        np.frombuffer(
            capture(ff(*opts, "-vn", "-ac", "2", "-ar", SR, "-f", "f32le", "-")), "<f4"
        )
        .reshape(-1, 2)
        .copy()
    )


def levels(path):
    p = sp.run(
        [
            "ffmpeg",
            "-nostats",
            "-hide_banner",
            "-i",
            str(path),
            "-vn",
            "-af",
            "loudnorm=I=-14:TP=-1.7:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    return json.loads(re.search(r'\{\s*"input_i".*?\}', p.stderr.decode(), re.S)[0])


def render(edl, tmp, music=None, sfx_dir=None):
    pack = Path(sfx_dir).resolve() if sfx_dir is not None else None
    manifest = (
        {entry["file"]: entry for entry in read(pack / "sfx_manifest.json")["files"]}
        if pack is not None else {}
    )
    source_energy = False
    log = []
    used = []
    last = -100
    wav = tmp / "program.wav"
    with wave.open(str(wav), "wb") as out:
        out.setparams((2, 2, SR, 0, "NONE", "not compressed"))
        for s in edl["shots"]:
            count = s["frames"] * (SR // FPS)
            voice = np.zeros((count, 2), np.float32)
            spec = s["audio"]
            if spec:
                src = decode(
                    edl["sources"][spec["source"]], spec["in"], spec["out"] - spec["in"]
                )
                length = min(len(src), count)
                voice[:length] = src[:length]
                # Prevent waveform discontinuities across destructive cuts.
                fade = min(192, length // 2)
                if fade:
                    voice[:fade] *= np.linspace(0, 1, fade)[:, None]
                    voice[length - fade : length] *= np.linspace(1, 0, fade)[:, None]
            source_energy = source_energy or bool(np.max(abs(voice)) > 0.001)
            mix = voice.copy()
            for e in sorted(s.get("events", []), key=lambda v: v["at"]):
                ix = round(e["at"] * FPS)
                ix = min(ix, s["frames"] - 1)
                at = (ix + s["frame"]) / FPS
                kind = e["kind"]
                record = dict(sec=at, kind=kind, evidence=e["evidence"])
                log.append(record)
                if e.get("native") or at - last < (
                    0.65 if s["section"] == "hook" else 1.15
                ):
                    record["skip"] = (
                        "native sound"
                        if e.get("native")
                        else "too close to previous cue"
                    )
                    continue
                if pack is None:
                    record["skip"] = "no optional SFX pack supplied"
                    continue
                files = [
                    manifest[name + ".mp3"]
                    for name in BANK[kind]
                    if name + ".mp3" in manifest and (pack / (name + ".mp3")).is_file()
                ]
                if kind == "paper" and not e.get("asset"):
                    files = [f for f in files if f["file"] == "Paper Page Flip.mp3"]
                if e.get("asset"):
                    if e["asset"] not in [f["file"] for f in files]:
                        raise ValueError(f"Asset unsuitable for {kind}: {e['asset']}")
                    files = [manifest[e["asset"]]]
                if not files:
                    record["skip"] = "no matching asset in the supplied SFX pack"
                    continue
                salt = edl["job"] + str(at)
                f = min(
                    files,
                    key=lambda v: (
                        v["pcm_signature"] in used[-3:],
                        used.count(v["pcm_signature"]),
                        hashlib.sha1((salt + v["file"]).encode()).hexdigest(),
                    ),
                )
                if used and f["pcm_signature"] == used[-1] and at - last < 3:
                    record["skip"] = "repeated waveform"
                    continue
                sig = decode(pack / f["file"])
                onset = round(f["onset_sec"] * SR)
                land = ix * (SR // FPS)
                # Discard long pre-roll. Preserve up to 35ms before the measured attack.
                preroll = min(land, onset, 1680)
                dest = land - preroll
                sig = sig[onset - preroll :][
                    : min(
                        count - dest,
                        round(
                            SR
                            * (
                                {
                                    "typing": 0.65,
                                    "success": 0.85,
                                    "paper": 0.55,
                                    "slide": 0.42,
                                }.get(kind, 0.35)
                            )
                        ),
                    )
                ]
                if len(sig) < 64:
                    record["skip"] = "insufficient tail"
                    continue
                active = f["loudness"]["active_upper_quartile_dbfs"]
                dst = TARGET[kind]
                area = voice[max(0, land - 4800) : min(count, land + 9600)]
                speaking = np.mean(area**2) > 0.0003
                if speaking:
                    dst -= 4
                gain = min(6, dst - active)
                sig *= 10 ** (gain / 20)
                edge = min(len(sig) // 3, round(SR * 0.035))
                sig[-edge:] *= np.linspace(1, 0, edge)[:, None]
                mix[dest : dest + len(sig)] += sig
                used.append(f["pcm_signature"])
                last = at
                record.update(
                    asset=f["file"],
                    gain_db=round(gain, 2),
                    speech_duck_db=4 if speaking else 0,
                    onset_sec=land / SR + s["frame"] / FPS,
                )
            # Job-wide headroom is restored during the two-pass master.
            if np.max(abs(mix)) > 1.85:
                raise ValueError("Source mix overload. Reduce the source or cue level.")
            out.writeframes((np.clip(mix * 0.5, -1, 1) * 32767).astype("<i2").tobytes())
    write(tmp / "sound-events.json", log)
    pre = wav
    if music:
        pre = tmp / "music-mix.wav"
        call(
            ff(
                "-i",
                wav,
                "-stream_loop",
                "-1",
                "-i",
                music,
                "-filter_complex",
                "[0:a]asplit=2[key][main];[1:a]volume=0.08[bg];[bg][key]sidechaincompress=threshold=0.012:ratio=7:attack=15:release=350[duck];[main][duck]amix=inputs=2:duration=first:normalize=0[m]",
                "-map",
                "[m]",
                "-ar",
                SR,
                pre,
            )
        )
    d = levels(pre)
    enc = tmp / "master.m4a"
    effects_only = (
        not source_energy and not music and any("asset" in event for event in log)
    )
    edl["effects_only"] = effects_only
    if effects_only:
        # A lone UI click should retain its editorial level instead of becoming program-loud.
        filt = "volume=6.0206dB"
    elif math.isfinite(float(d["input_i"])):
        filt = f"loudnorm=I=-14:TP=-1.7:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true"
    else:
        if float(d["input_tp"]) == -math.inf:
            edl["silent_program"] = True
        filt = "anull"
    # AAC reconstruction can overshoot. Check the delivered stream and correct if needed.
    for attempt in range(3):
        call(
            ff(
                "-i",
                pre,
                "-af",
                filt,
                "-ar",
                SR,
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                enc,
            )
        )
        m = levels(enc)
        loud = float(m["input_i"])
        peak = float(m["input_tp"])
        if effects_only and peak <= -1:
            break
        if not math.isfinite(loud) or (abs(loud + 14) <= 0.6 and peak <= -1):
            break
        gain = max(-3, min(3, -14 - loud))
        filt += f",volume={gain:.3f}dB,alimiter=limit=0.81:level=0:latency=1"
    return enc, log
