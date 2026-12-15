from media import *
import argparse, io, numpy as np
from PIL import Image, ImageDraw


def prepare(raw, out, voice=(), model=None):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    assets = {}
    metas = {}
    transcriber = None
    for group, items in [("screen", raw), ("voice", voice)]:
        for i, item in enumerate(items, 1):
            p = Path(item).resolve()
            key = f"{group}{i}"
            m = probe(p)
            dur = duration(m)
            assets[key] = os.path.relpath(p, out)
            if group == "screen" and not has(m, "video"):
                raise ValueError(f"{p} needs a video stream")
            times = []
            if has(m, "video"):
                # Probe each detected change, plus context in long static holds. Downscaled frames share source time.
                proc = sp.run(
                    [
                        "ffmpeg",
                        "-nostats",
                        "-i",
                        str(p),
                        "-an",
                        "-vf",
                        "fps=3,scale=256:-2,select='gt(scene,0.24)',showinfo",
                        "-f",
                        "null",
                        "-",
                    ],
                    capture_output=True,
                )
                proc.check_returncode()
                import re

                cuts = [
                    float(t)
                    for t in re.findall(
                        r"pts_time:([0-9.]+)", proc.stderr.decode(errors="replace")
                    )
                ]
                times = sorted(
                    set(
                        round(max(0, min(dur - 0.09, t)), 2)
                        for t in [
                            0,
                            *[v + 0.16 for v in cuts],
                            *range(0, math.ceil(dur), 18),
                            dur * 0.5,
                            dur - 0.25,
                        ]
                    )
                )
                for page in range(0, len(times), 24):
                    batch = times[page : page + 24]
                    sheet = Image.new(
                        "RGB", (960, math.ceil(len(batch) / 4) * 160), "#222"
                    )
                    d = ImageDraw.Draw(sheet)
                    for j, t in enumerate(batch):
                        img = Image.open(
                            io.BytesIO(
                                capture(
                                    ff(
                                        "-ss",
                                        t,
                                        "-i",
                                        p,
                                        "-map",
                                        "0:v:0",
                                        "-frames:v",
                                        1,
                                        "-vf",
                                        "scale=240:134:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=240:134:(ow-iw)/2:(oh-ih)/2",
                                        "-c:v",
                                        "mjpeg",
                                        "-f",
                                        "image2pipe",
                                        "-",
                                    )
                                )
                            )
                        )
                        x = j % 4 * 240
                        y = j // 4 * 160
                        sheet.paste(img, (x, y))
                        d.text((x + 3, y + 137), f"{key}  {t:.2f}s")
                    sheet.save(out / f"{key}-sheet-{page // 24 + 1:02}.jpg")
            transcript = None
            if model and has(m, "audio"):
                if transcriber is None:
                    from faster_whisper import WhisperModel

                    transcriber = WhisperModel(
                        str(model),
                        device="cpu",
                        compute_type="int8",
                        cpu_threads=2,
                        local_files_only=True,
                    )
                seg, info = transcriber.transcribe(
                    str(p), word_timestamps=True, vad_filter=True
                )
                transcript = f"{key}-words.json"
                write(
                    out / transcript,
                    [
                        {
                            "start": s.start,
                            "end": s.end,
                            "text": s.text,
                            "words": [
                                {"start": v.start, "end": v.end, "word": v.word.strip()}
                                for v in (s.words or [])
                            ],
                        }
                        for s in seg
                    ],
                )
            metas[key] = dict(
                duration=dur,
                thumb_times=times,
                audio=has(m, "audio"),
                transcript=transcript,
            )
    write(out / "inventory.json", dict(sources=assets, media=metas))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--raw", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--voice", nargs="*", default=[])
    p.add_argument("--model", help="local faster-whisper model directory")
    a = p.parse_args()
    prepare(a.raw, a.out, a.voice, a.model)
