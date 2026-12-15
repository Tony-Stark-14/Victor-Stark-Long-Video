from media import *
from sound import levels
from measure import sync_checks, dark_samples
from PIL import Image, ImageDraw
import io, hashlib, re, numpy as np


def assess(path, edl, work, events):
    path = Path(path)
    meta = probe(path)
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    a = next(s for s in meta["streams"] if s["codec_type"] == "audio")
    digest = (
        hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
        if hasattr(hashlib, "file_digest")
        else hashlib.sha256(path.read_bytes()).hexdigest()
    )
    count = int(
        capture(
            [
                "ffprobe",
                "-v",
                "error",
                "-count_frames",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_read_frames",
                "-of",
                "csv=p=0",
                path,
            ]
        ).strip()
    )
    call(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            path,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ]
    )
    m = levels(path)
    loud = float(m["input_i"])
    peak = float(m["input_tp"])
    expected_audio = (
        any(s["audio"] for s in edl["shots"])
        or any("asset" in e for e in events)
        or edl.get("music")
    )
    if (
        edl.get("silent_program")
        and not any(s.get("words") for s in edl["shots"])
        and not any("asset" in e for e in events)
    ):
        expected_audio = False
    checks = {
        "Full decoded frame count": (count == edl["frames"], str(count)),
        "Canvas and frame rate": (
            (v["width"], v["height"], v["avg_frame_rate"]) == (1920, 1080, "30/1"),
            f"{v['width']}×{v['height']} · {v['avg_frame_rate']}",
        ),
        "Stereo / rate": (
            a["channels"] == 2 and a["sample_rate"] == "48000",
            f"{a['channels']} ch · {a['sample_rate']} Hz",
        ),
        "A/V start and end": (
            abs(float(a["start_time"]) - float(v["start_time"])) <= 1 / FPS
            and abs(float(a["duration"]) - float(v["duration"])) <= 0.05,
            f"{float(a['duration']) - float(v['duration']):+.3f} s end difference",
        ),
        "Program loudness": (
            abs(loud + 14) <= 0.6 if expected_audio else loud == -math.inf,
            f"{loud} LUFS-I",
        ),
        "True peak": (peak <= -1, f"{peak} dBTP"),
    }
    if edl.get("effects_only"):
        checks["Program loudness"] = (
            math.isfinite(peak) and peak <= -1,
            f"{loud} LUFS-I · sparse SFX, preserved cue gain",
        )
    reference = work / ("music-mix.wav" if edl.get("music") else "program.wav")
    anchors = sync_checks(reference, path, count / FPS)
    reliable = [v for v in anchors if v[2] >= 0.65]
    sync_ok = all(abs(v[1]) <= 1000 / FPS for v in reliable)
    sync_msg = (
        ", ".join(
            f"{t:.2f}s: {offset:+.1f} ms (r={r:.2f})" for t, offset, r in reliable
        )
        or "no usable audio anchors"
    )
    checks["Encoded audio alignment"] = (sync_ok, sync_msg)
    dark = dark_samples(path)
    points = {}

    def mark(i, reason):
        points.setdefault(min(count - 1, max(0, i)), []).append(reason)

    for s in edl["shots"]:
        f = s["frame"]
        n = s["frames"]
        mark(f, "cut in")
        mark(f + n - 1, "cut out")
        mark(f + n // 2, s["layout"])
        if s.get("end_view") and s.get("end_view") != s.get("start_view"):
            for j in (0.2, 0.45, 0.7):
                mark(f + round((n - 1) * j), "camera")
        if s.get("captions", "none") != "none":
            for w in s.get("words", []):
                mark(f + int((w["at"] + w["end"]) * FPS / 2), "caption")
    for e in events:
        if "asset" in e:
            mark(round(e["sec"] * FPS), e["kind"])
    for time in dark:
        mark(round(time * FPS), "check dark frame")
    ordered = sorted(points)
    for j in range(0, len(ordered), 24):
        batch = ordered[j : j + 24]
        sheet = Image.new("RGB", (1200, math.ceil(len(batch) / 4) * 198), "#29252a")
        d = ImageDraw.Draw(sheet)
        for k, i in enumerate(batch):
            buf = capture(
                ff(
                    "-ss",
                    f"{i / FPS:.8f}",
                    "-i",
                    path,
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=300:168",
                    "-c:v",
                    "mjpeg",
                    "-f",
                    "image2pipe",
                    "-",
                )
            )
            im = Image.open(io.BytesIO(buf))
            x = k % 4 * 300
            y = k // 4 * 198
            sheet.paste(im, (x, y))
            d.text((x + 3, y + 169), f"{i / FPS:.2f}s  " + ", ".join(points[i])[:30])
        sheet.save(work / f"qa-{j // 24 + 1:03}.jpg", quality=90)
    ok = all(v[0] for v in checks.values())
    lines = [
        "# Editorial QA",
        "",
        f"Technical QA {'passed' if ok else 'FAILED'}. Playback review pending.",
        "",
        "| Check | Result | Measurement |",
        "|---|---|---|",
    ] + [
        f"| {k} | {'pass' if p else 'FAIL'} | {val} |" for k, (p, val) in checks.items()
    ]
    lines += [
        "",
        f"{len(ordered)} picture samples. {sum('asset' in e for e in events)} placed sound cues. Review source correspondence, captions, mix and settled camera in motion.",
        f"Black-frame candidates (every tenth frame): {len(dark)}. Inspect any marked sheets.",
        f"SHA-256 {digest}",
    ]
    (work / "qa_report.md").write_text("\n".join(lines) + "\n")
    return ok
