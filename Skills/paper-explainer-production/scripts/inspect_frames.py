"""Extract a small inclusive frame range at native resolution and original PTS."""

import argparse
from pathlib import Path
import subprocess
from audit import probe, tc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("video", type=Path)
parser.add_argument("first", type=int)
parser.add_argument("last", type=int)
parser.add_argument("out", type=Path)
args = parser.parse_args()
video = args.video.resolve(strict=True)
meta = probe(video, "-show_streams", "-show_format")
stream = next(
    s
    for s in meta["streams"]
    if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
)
frames = probe(
    video,
    "-select_streams",
    str(stream["index"]),
    "-show_frames",
    "-show_entries",
    "frame=best_effort_timestamp_time",
)["frames"]
if not 0 <= args.first <= args.last < len(frames):
    parser.error("Choose an inclusive range within the video.")
args.out.mkdir(parents=True, exist_ok=False)
origin = float(
    meta["format"].get("start_time", frames[0]["best_effort_timestamp_time"])
)
subprocess.run(
    [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(video),
        "-map",
        f"0:{stream['index']}",
        "-an",
        "-vf",
        f"select='between(n,{args.first},{args.last})'",
        "-fps_mode",
        "passthrough",
        "-start_number",
        str(args.first),
        "-frames:v",
        str(args.last - args.first + 1),
        str(args.out / "frame-%08d.png"),
    ],
    check=True,
)
for i in range(args.first, args.last + 1):
    p = args.out / f"frame-{i:08}.png"
    if not p.is_file():
        raise RuntimeError(f"Missing frame {i}")
    print(i, tc(float(frames[i]["best_effort_timestamp_time"]) - origin), p)
