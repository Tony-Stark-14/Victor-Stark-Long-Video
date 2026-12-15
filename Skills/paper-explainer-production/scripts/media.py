from pathlib import Path
import json, subprocess as sp, tempfile, os, math

ROOT = Path(__file__).resolve().parents[1]
FPS = 30


def call(args, **kw):
    return sp.run([str(x) for x in args], check=True, **kw)


def capture(args):
    return call(args, stdout=sp.PIPE).stdout


def probe(path):
    return json.loads(
        capture(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                path,
            ]
        )
    )


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, delete=False, encoding="utf8"
    ) as f:
        json.dump(data, f, indent=2, ensure_ascii=False, allow_nan=False)
        name = f.name
    os.replace(name, path)


def read(path):
    return json.loads(Path(path).read_text())


def duration(meta):
    return float(meta["format"]["duration"])


def has(meta, kind):
    return any(s["codec_type"] == kind for s in meta["streams"])


def ff(*args):
    return ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *args]


def window(spec, sources, metadata, kind):
    key = spec["source"]
    a = float(spec["in"])
    b = float(spec["out"])
    if (
        key not in sources
        or not has(metadata[key], kind)
        or not (0 <= a < b <= duration(metadata[key]) + 0.025)
    ):
        raise ValueError(f"Invalid {kind} window {spec}")
    return key, a, b
