"""Subpixel camera and typographic layouts in canvas coordinates."""

from media import *
from paper import make_sheet


def stamp(t):
    n = round(100 * t)
    return f"{n // 360000}:{n // 6000 % 60:02}:{n // 100 % 60:02}.{n % 100:02}"


def clean(t):
    return (
        str(t)
        .replace("\\", "／")
        .replace("{", "(")
        .replace("}", ")")
        .replace("\n", r"\N")
    )


def overlays(s, palette, dest):
    dur = s["frames"] / FPS
    layout = s["layout"]
    ink = "241E22"
    accent = palette[1]

    def col(rgb):
        return "&H" + "".join(reversed([rgb[i : i + 2] for i in (0, 2, 4)])) + "&"

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Arial,70,&H00FFFFFF,&H00FFFFFF,&H00241E22,&H00000000,-1,0,0,0,100,100,0,0,1,3,0,5,20,20,20,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []

    def line(
        text,
        x,
        y,
        size,
        *,
        start=0,
        end=dur,
        align=5,
        color="FFFFFF",
        stroke=1,
        italic=0,
        box=False,
    ):
        if not text or end <= start:
            return
        tag = rf"{{\an{align}\pos({x},{y})\fs{size}\i{italic}\c{col(color)}\bord{stroke}\3c{col(ink)}"
        if box:
            tag += r"\shad2"
        lines.append(
            f"Dialogue: 1,{stamp(start)},{stamp(end)},Main,,0,0,0,,{tag}}}"
            + clean(text)
        )

    pos = s.get("position", "top-left")
    x = 110 if "left" in pos else 1810
    y = 108 if "top" in pos else 963
    if layout == "stat":
        line(s["metric"], 460, 452, 126)
        line(s["label"], 460, 594, 48)
    elif layout == "pill":
        line(s["label"], x, y, 46, align=4 if "left" in pos else 6, stroke=5, box=True)
    elif layout == "pair":
        line(s.get("left_label", ""), 478, 946, 42, color=ink, stroke=0)
        line(s.get("right_label", ""), 1440, 946, 42, color=ink, stroke=0)
    elif layout == "resource":
        line(s["resource"], 960, 862, 65)
        line(s["cta"], 960, 950, 44)
    elif layout == "outro":
        line(s["cta"], 960, 944, 53)
    elif layout == "bridge":
        line(s["cta"], 960, 960, 52, color=ink, stroke=0)
    elif layout == "comment":
        line(s["question"], 960, 843, 50)
        words = s["cta"].split()
        step = min(0.12, dur * 0.38 / max(1, len(words)))
        for j in range(len(words)):
            line(
                " ".join(words[: j + 1]),
                960,
                940,
                53,
                start=j * step,
                end=(j + 1) * step if j < len(words) - 1 else dur,
            )
    if s.get("instruction"):
        line(s["instruction"], 960, 990, 55, stroke=5, box=True)
    cap = s.get("captions", "none")
    if cap != "none":
        for w in s.get("words", []):
            line(
                w["text"].upper(),
                960,
                {"paper": 540, "upper": 155, "lower": 804}[cap],
                94 if cap == "paper" else 73,
                start=w["at"],
                end=w["end"],
                italic=1,
                stroke=6,
            )
    dest.write_text(header + "\n".join(lines) + "\n")


def camera(s):
    a = s.get("start_view", [0.5, 0.5, 1])
    b = s.get("end_view", a)
    sec = s["frames"] / FPS

    def bounds(v):
        x, y, z = v
        w, h = 1920 / z, 1080 / z
        return (
            max(0, min(1920 - w, x * 1920 - w / 2)),
            max(0, min(1080 - h, y * 1080 - h / 2)),
            w,
            h,
        )

    if sec < 2.3:
        b = a
    if a == b and a[2] == 1:
        return ""
    a, b = bounds(a), bounds(b)
    u = f"clip((in/30-0.25)/{max(0.1, min(2.95, sec - 0.55)):.5f},0,1)"
    ease = f"({u}^3*(10+{u}*(-15+6*{u})))"
    opts = []
    for j, (cx, cy) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]):
        for axis, idx, f in [("x", 0, cx), ("y", 1, cy)]:
            p = a[idx] + f * a[idx + 2]
            q = b[idx] + f * b[idx + 2]
            opts.append(f"{axis}{j}='{p:.5f}+{q - p:.5f}*{ease}'")
    return (
        ",perspective="
        + ":".join(opts)
        + ":sense=source:eval=frame:interpolation=cubic"
    )


def shot(s, paths, palette, tmp, index):
    layout = s["layout"]
    n = s["frames"]
    sec = n / FPS
    args = []
    g = []
    paper = "0x" + palette[0]
    accent = "0x" + palette[1]

    def feed(spec, w, h, name, count=n):
        k, a, b = spec["source"], spec["in"], spec["out"]
        idx = len(args) // 6
        args.extend(["-ss", a, "-t", b - a, "-i", paths[k]])
        crop = ""
        if "crop" in spec:
            x, y, cw, ch = spec["crop"]
            crop = f"crop=trunc(iw*{cw}/2)*2:trunc(ih*{ch}/2)*2:iw*{x}:ih*{y},"
        g.append(
            f"[{idx}:v:0]{crop}setpts=(PTS-STARTPTS)*{count / FPS / (b - a):.9f},fps=30,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color={paper},setsar=1,tpad=stop_mode=clone:stop_duration={count / FPS:.5f},trim=end_frame={count},setpts=PTS-STARTPTS[{name}]"
        )

    def pad(w, h, x, y, color=paper):
        return f"pad={w}:{h}:{x}:{y}:color={color}"

    if layout == "montage":
        split = max(1, min(n - 1, round(n * 0.43)))
        feed(s, 1920, 1080, "a", split)
        feed(s["other"], 1920, 1080, "b", n - split)
        g.append("[a][b]concat=n=2:v=1:a=0[base]")
    elif layout == "pair":
        feed(s, 916, 814, "a")
        feed(s["other"], 916, 814, "b")
        g += ["[a]" + pad(1920, 1080, 28, 88) + "[bg]", "[bg][b]overlay=976:88[base]"]
    elif layout == "pip":
        feed(s, 1920, 1080, "a")
        feed(s["other"], 524, 312, "b")
        x = 56 if "left" in s.get("position", "top-right") else 1340
        y = 56 if "top" in s.get("position", "top-right") else 712
        g += [
            "[b]pad=534:322:5:5:color=" + accent + "[rim]",
            f"[a][rim]overlay={x}:{y}[base]",
        ]
    elif layout == "stat":
        feed(s, 880, 860, "a")
        g += ["[a]" + pad(1920, 1080, 970, 110, accent) + "[base]"]
    elif layout in ("proof", "bridge"):
        feed(s, 1744, 860, "a")
        g += ["[a]" + pad(1920, 1080, 88, 64) + "[base]"]
    elif layout in ("resource", "comment", "outro"):
        feed(s, 1920, 780 if layout != "outro" else 870, "a")
        g += [
            "[a]"
            + pad(1920, 1080, 0, 0, "0x29252A" if layout != "outro" else accent)
            + "[base]"
        ]
    else:
        feed(s, 1920, 1080, "a")
        g += ["[a]null" + camera(s) + "[base]"]
    ass = tmp / f"s{index}.ass"
    overlays(s, palette, ass)
    stage = ""
    next_input = len(args) // 6

    def paper_layer(regions, tag, enable=""):
        nonlocal next_input
        name = f"paper-{index}-{tag}.png"
        make_sheet(tmp / name, palette[0], regions, paths)
        args.extend(["-i", tmp / name])
        g.append(f"[base][{next_input}:v]overlay=0:0{enable}[{tag}]")
        next_input += 1
        return tag

    picture = "base"
    if layout in ("proof", "bridge", "pair"):
        regions = (
            [(s, 88, 64, 1744, 860)]
            if layout != "pair"
            else [(s, 28, 88, 916, 814), (s["other"], 976, 88, 916, 814)]
        )
        picture = paper_layer(regions, "stock")
    if s.get("captions") == "paper" and s.get("words"):
        name = f"words-{index}.png"
        make_sheet(tmp / name, palette[0], [], paths)
        args.extend(["-i", tmp / name])
        spans = "+".join(f"gte(t,{w['at']})*lt(t,{w['end']})" for w in s["words"])
        g.append(f"[{picture}][{next_input}:v]overlay=0:0:enable='{spans}'[wordstage]")
        picture = "wordstage"
    if layout == "pill":
        left = "left" in s.get("position", "top-left")
        top = "top" in s.get("position", "top-left")
        width = min(1080, 96 + 30 * len(s["label"]))
        stage += f"drawbox=x={80 if left else 1840 - width}:y={64 if top else 919}:w={width}:h=88:color={accent}@0.94:t=fill,"
    g.append(f"[{picture}]{stage}ass={ass.name},format=yuv420p[v]")
    dest = tmp / f"s{index:04}.mp4"
    call(
        ff(
            "-filter_complex_threads",
            "3",
            *args,
            "-filter_complex",
            ";".join(g),
            "-map",
            "[v]",
            "-frames:v",
            n,
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-video_track_timescale",
            "90000",
            dest,
        ),
        cwd=tmp,
    )
    return dest
