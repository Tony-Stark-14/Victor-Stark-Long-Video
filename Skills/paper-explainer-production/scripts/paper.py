"""Draw the cream stock behind proof frames without recoloring the source."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image
from media import probe


@lru_cache(maxsize=32)
def dimensions(path):
    stream = next(s for s in probe(path)["streams"] if s["codec_type"] == "video")
    width, height = stream["width"], stream["height"]
    sar = stream.get("sample_aspect_ratio", "1:1")
    if ":" in sar:
        num, den = map(int, sar.split(":"))
        if num and den:
            width *= num / den
    rotation = next(
        (
            s.get("rotation", 0)
            for s in stream.get("side_data_list", [])
            if "rotation" in s
        ),
        0,
    )
    return (height, width) if abs(rotation) % 180 == 90 else (width, height)


@lru_cache(maxsize=4)
def stock(color):
    # The darkening lives in the margins, leaving a quieter field behind the type.
    y, x = np.ogrid[-1:1:1080j, -1:1:1920j]
    edge = np.clip((x**4 + y**4 - 0.25) / 1.75, 0, 1)
    grain = np.random.default_rng(17).normal(0, 1.3, (1080, 1920))
    rgb = list(bytes.fromhex(color))
    return np.clip(
        np.array(rgb)[None, None, :] * (1 - 0.39 * edge[:, :, None])
        + grain[:, :, None],
        0,
        255,
    ).astype("uint8")


def make_sheet(path, color, regions, paths):
    alpha = np.full((1080, 1920), 255, dtype=np.uint8)
    for spec, x, y, width, height in regions:
        sw, sh = dimensions(paths[spec["source"]])
        if "crop" in spec:
            sw *= spec["crop"][2]
            sh *= spec["crop"][3]
        factor = min(width / sw, height / sh)
        w, h = max(2, 2 * round(sw * factor / 2)), max(2, 2 * round(sh * factor / 2))
        left, top = x + (width - w) // 2, y + (height - h) // 2
        # A one-pixel border keeps the photographed source edge clean.
        alpha[top + 1 : top + h - 1, left + 1 : left + w - 1] = 0
    Image.fromarray(np.dstack([stock(color), alpha])).save(path, compress_level=1)
