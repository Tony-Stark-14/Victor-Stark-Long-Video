"""Inspect every displayed frame and the selected audio program. Input is read-only."""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

W, H = 256, 144


def probe(path, *opts):
    return json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", *opts, "-of", "json", str(path)]
        )
    )


def tc(seconds):
    ms = round(max(0, seconds) * 1000)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"
    )


@dataclass
class Issue:
    start: float
    end: float
    frames: str
    kind: str
    evidence: str
    action: str
    status: str = "Review"


def number(value, default=None):
    try:
        v = float(value)
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def sheet_writer(folder, image, index, pts, sheet):
    if index % 48 == 0:
        sheet = Image.new("RGB", (6 * 192, 8 * 128), "#202020")
    x, y = index % 6 * 192, index % 48 // 6 * 128
    thumb = image.copy()
    thumb.thumbnail((192, 106))
    sheet.paste(thumb, (x + (192 - thumb.width) // 2, y))
    ImageDraw.Draw(sheet).text((x + 3, y + 107), f"{index}  {tc(pts)}", fill="white")
    if index % 48 == 47:
        sheet.save(folder / f"frames-{index // 48:05}.jpg", quality=84)
    return sheet


def frame_scan(path, stream, timings, origin, end, issues, sheets):
    times = [float(f["best_effort_timestamp_time"]) - origin for f in timings]
    nominal = np.median(np.diff(times)) if len(times) > 1 else end - times[0]
    nominal = max(0.001, float(nominal))
    spans = {}

    def finish(key, last):
        start = spans.pop(key, None)
        if start is None:
            return
        right = times[last + 1] if last + 1 < len(times) else end
        if key == "Still image" and right - times[start] < 2:
            return
        messages = {
            "Near-black picture": (
                "At least 99% of luma samples are within the bottom 3% of range.",
                "Inspect the full-resolution frame and its neighbors. Trim an unintended blackout.",
            ),
            "Near-white picture": (
                "At least 99% of luma samples are within the top 3% of range.",
                "Check whether this is an intentional white card or a stray flash.",
            ),
            "Still image": (
                "Adjacent 256×144 pictures have mean luma change below 0.12 levels.",
                "Check cursor, word timing and narration. Keep a deliberate reading hold.",
            ),
        }
        desc, fix = messages[key]
        issues.append(Issue(times[start], right, f"{start}–{last}", key, desc, fix))

    def track(key, active, i):
        if active:
            spans.setdefault(key, max(0, i - 1) if key == "Still image" else i)
        elif key in spans:
            finish(key, i - 1)

    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        f"0:{stream['index']}",
        "-an",
        "-sn",
        "-vf",
        f"scale={W}:{H}:flags=area,setsar=1,format=rgb24",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    count = 0
    previous = older = None
    last_diff = 0
    sheet = None
    with tempfile.TemporaryFile() as errors:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errors) as proc:
            try:
                while True:
                    raw = proc.stdout.read(W * H * 3)
                    if not raw:
                        break
                    if len(raw) != W * H * 3 or count >= len(times):
                        raise ValueError("Frame payload and timestamp index disagree.")
                    rgb = np.frombuffer(raw, "uint8").reshape(H, W, 3)
                    luma = np.asarray(Image.fromarray(rgb).convert("L"), dtype=np.int16)
                    i = count
                    if sheets:
                        # Reconstruct display aspect ratio in the contact sheets.
                        dw, dh = stream["display_size"]
                        ar = dw / dh
                        thumb = Image.fromarray(rgb).resize(
                            (
                                max(1, int(min(192, 106 * ar))),
                                max(1, int(min(106, 192 / ar))),
                            ),
                            Image.Resampling.LANCZOS,
                        )
                        sheet = sheet_writer(sheets, thumb, i, times[i], sheet)
                    track("Near-black picture", np.mean(luma <= 8) >= 0.99, i)
                    track("Near-white picture", np.mean(luma >= 247) >= 0.99, i)
                    diff = float(np.abs(luma - previous).mean()) if i else 0
                    track("Still image", i > 0 and diff < 0.12, i)
                    if (
                        older is not None
                        and last_diff > 22
                        and diff > 22
                        and np.abs(luma - older).mean() < 4
                    ):
                        issues.append(
                            Issue(
                                times[i - 1],
                                times[i],
                                str(i - 1),
                                "One-frame interruption",
                                f"The middle picture differs by {last_diff:.1f} and {diff:.1f} mean luma levels from its neighbors; the neighbors closely match.",
                                "Step through A/B/A at source resolution. Remove the middle frame if it is an accidental insert.",
                            )
                        )
                    if i and times[i] - times[i - 1] > max(0.12, nominal * 3.5):
                        issues.append(
                            Issue(
                                times[i - 1],
                                times[i],
                                str(i - 1),
                                "Long display interval",
                                f"{(times[i] - times[i - 1]) * 1000:.0f} ms between presentation timestamps; median {nominal * 1000:.1f} ms.",
                                "Play this interval. Variable-rate screen capture can legitimately hold one image.",
                            )
                        )
                    older, previous, last_diff = previous, luma, diff
                    count += 1
            finally:
                proc.stdout.close()
            if proc.wait():
                errors.seek(0)
                raise ValueError(
                    f"Decode stopped after {count} frames: "
                    + errors.read(700).decode(errors="replace")
                )
    if count != len(times):
        raise ValueError(f"Inspected {count} frames, timestamp index has {len(times)}.")
    for key in list(spans):
        finish(key, count - 1)
    if sheets and count % 48:
        sheet.save(sheets / f"frames-{(count - 1) // 48:05}.jpg", quality=84)
    return count


def audio_scan(path, track, origin, duration, issues):
    offset = number(track.get("start_time"), origin) - origin
    filters = "asetpts=PTS-STARTPTS,silencedetect=n=-45dB:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json"
    result = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-xerror",
            "-i",
            str(path),
            "-map",
            f"0:{track['index']}",
            "-vn",
            "-af",
            filters,
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
    )
    if result.returncode:
        raise ValueError(
            "Audio decode failed: " + result.stderr.decode(errors="replace")[-500:]
        )
    log = result.stderr.decode(errors="replace")
    metrics = json.loads(re.search(r'\{\s*"input_i".*?\}', log, re.S).group())
    for start, stop in zip(
        re.findall(r"silence_start: ([-.\d]+)", log),
        re.findall(r"silence_end: ([-.\d]+)", log),
    ):
        issues.append(
            Issue(
                offset + float(start),
                offset + float(stop),
                "—",
                "Quiet audio",
                f"Stream {track['index']}: all channels below −45 dBFS for at least 1.5 s.",
                "Listen across both boundaries. Keep deliberate pauses; repair missing narration if audible.",
            )
        )
    peak = number(metrics["input_tp"])
    if peak is not None and peak > -1:
        issues.append(
            Issue(
                max(0, offset),
                duration,
                "program",
                "True peak above delivery target",
                f"Maximum {peak:+.2f} dBTP in this program; target ≤ −1 dBTP. Peak location is unmeasured.",
                "Lower the limiter ceiling and remeasure the encoded export.",
                "Measured",
            )
        )
    return f"stream {track['index']}, {track.get('channels', '?')} ch, {track.get('sample_rate', '?')} Hz, {metrics['input_i']} LUFS-I, {metrics['input_tp']} dBTP"


def scan(args):
    path = args.video.resolve(strict=True)
    out = (args.report or path.with_name(path.stem + "-qa.md")).resolve()
    if out == path or out.suffix.lower() != ".md":
        raise ValueError("Choose a distinct .md report path.")
    if out.exists():
        raise FileExistsError(
            f"Existing report preserved. Choose a new --report path: {out}"
        )
    issues = []
    summary = []
    completed = False
    try:
        meta = probe(path, "-show_streams", "-show_format")
        streams = meta["streams"]
        video = next(
            s
            for s in streams
            if s["codec_type"] == "video"
            and not s.get("disposition", {}).get("attached_pic")
        )
        idx = video["index"]
        extra = [
            str(s["index"])
            for s in streams
            if s["codec_type"] == "video"
            and s["index"] != idx
            and not s.get("disposition", {}).get("attached_pic")
        ]
        if extra:
            summary.append(
                "Additional video angles outside primary frame scan: "
                + ", ".join(extra)
                + ". Review separately if used in delivery."
            )
        timings = probe(
            path,
            "-select_streams",
            str(idx),
            "-show_frames",
            "-show_entries",
            "frame=best_effort_timestamp_time,duration_time,pkt_duration_time",
        )["frames"]
        pts = [float(f["best_effort_timestamp_time"]) for f in timings]
        if not pts or any(b <= a for a, b in zip(pts, pts[1:])):
            raise ValueError("Missing or non-increasing video presentation timestamps.")
        origin = number(meta["format"].get("start_time"), pts[0])
        step = (
            number(timings[-1].get("duration_time"))
            or number(timings[-1].get("pkt_duration_time"))
            or (float(np.median(np.diff(pts))) if len(pts) > 1 else 0)
        )
        end = pts[-1] - origin + step
        dar = video.get("display_aspect_ratio", "").split(":")
        ratio = (
            float(dar[0]) / float(dar[1])
            if len(dar) == 2 and number(dar[1], 0) > 0 and number(dar[0], 0) > 0
            else video["width"] / video["height"]
        )
        if any(
            abs(s.get("rotation", 0)) % 180 == 90
            for s in video.get("side_data_list", [])
        ):
            ratio = 1 / ratio
        video["display_size"] = (ratio, 1)
        if args.sheets:
            args.sheets.mkdir(parents=True, exist_ok=False)
        n = frame_scan(path, video, timings, origin, end, issues, args.sheets)
        summary.append(
            f"Picture stream {idx}: {n:,}/{len(timings):,} indexed frames analyzed, {video['width']}×{video['height']}, {tc(pts[0] - origin)}–{tc(end)}."
        )
        declared = video.get("nb_frames")
        if declared and declared.isdigit() and n != int(declared):
            raise ValueError(f"Container declares {declared} frames; {n} decoded.")
        audios = [s for s in streams if s["codec_type"] == "audio"]
        for track in audios:
            aend = (
                number(track.get("start_time"), origin)
                - origin
                + number(track.get("duration"), end)
            )
            summary.append(
                "Audio " + audio_scan(path, track, origin, aend, issues) + "."
            )
            if number(track.get("duration")) is not None and abs(aend - end) > 0.12:
                issues.append(
                    Issue(
                        min(aend, end),
                        max(aend, end),
                        "—",
                        "Unequal stream endings",
                        f"Audio stream {track['index']} ends {aend - end:+.3f} s relative to picture.",
                        "Play the tail. Trim or extend only if the difference cuts off content.",
                    )
                )
        if not audios:
            summary.append(
                "No audio track. Confirm whether silent delivery was intended."
            )
        summary.append(
            "Presentation-order frame indices are zero-based. End times are exclusive. Audio/visual sync and editorial meaning need playback."
        )
        completed = True
    except (
        ValueError,
        KeyError,
        StopIteration,
        AttributeError,
        subprocess.SubprocessError,
        OSError,
    ) as exc:
        summary.append("Incomplete inspection: " + (str(exc) or type(exc).__name__))

    def esc(x):
        return str(x).replace("|", "\\|").replace("\n", " ")

    lines = [
        "# Video QA — " + path.name,
        "",
        "**Status:** "
        + (
            "Technical scan complete. Editorial review pending."
            if completed
            else "Incomplete."
        ),
        "",
        "## Coverage",
        "",
    ] + ["- " + v for v in summary]
    lines += [
        "",
        "## Timestamped findings and review cues",
        "",
        "| Start–end | Frame(s) | Status | Issue | Evidence | Suggested edit |",
        "|---|---|---|---|---|---|",
    ]
    for issue in sorted(issues, key=lambda x: (x.start, x.end, x.kind)):
        lines.append(
            "| "
            + " | ".join(
                esc(v)
                for v in [
                    tc(issue.start) + "–" + tc(issue.end),
                    issue.frames,
                    issue.status,
                    issue.kind,
                    issue.evidence,
                    issue.action,
                ]
            )
            + " |"
        )
    if not issues:
        lines += ["", "No automated cues in the completed checks."]
    lines += [
        "",
        "## Editorial review",
        "",
        "Pending. Record reviewed intervals, timecoded findings, dismissed cues, and any unverified areas before assigning the final verdict.",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")
    print(out)
    return 0 if completed else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--sheets",
        type=Path,
        help="New work directory for contact sheets covering every frame.",
    )
    raise SystemExit(scan(parser.parse_args()))
