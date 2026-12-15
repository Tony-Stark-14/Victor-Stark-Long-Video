"""Measure decoded frames and export alignment, including interior timeline anchors."""

import numpy as np
from media import FPS, capture, ff


def audio_window(path, start, duration):
    data = capture(
        ff(
            "-ss",
            f"{start:.7f}",
            "-i",
            path,
            "-t",
            f"{duration:.7f}",
            "-vn",
            "-ac",
            1,
            "-ar",
            8000,
            "-f",
            "f32le",
            "-",
        )
    )
    return np.frombuffer(data, "<f4").astype(np.float64)


def sync_checks(reference, movie, duration):
    anchors = []
    samples_per_second = 8000
    for fraction in (0.1, 0.5, 0.9):
        width = min(0.8, duration * 0.36)
        margin = min(0.125, (duration - width) / 4)
        start = max(
            margin, min(duration - width - margin, duration * fraction - width / 2)
        )
        ref = audio_window(reference, start, width)
        encoded = audio_window(movie, start - margin, width + 2 * margin)
        if len(ref) < 150 or len(encoded) < len(ref):
            continue
        ref -= ref.mean()
        energy = np.linalg.norm(ref)
        if energy < 0.001:
            continue
        # Normalize each candidate independently so mastering gain does not bias lag.
        cumulative = np.r_[0.0, np.cumsum(encoded**2)]
        window_energy = cumulative[len(ref) :] - cumulative[: -len(ref)]
        cov = np.correlate(encoded, ref, mode="valid")
        similarity = cov / (energy * np.sqrt(np.maximum(1e-15, window_energy)))
        best = int(np.argmax(similarity))
        anchors.append(
            (start, (best / samples_per_second - margin) * 1000, similarity[best])
        )
    return anchors


def dark_samples(movie):
    data = capture(
        ff(
            "-i",
            movie,
            "-an",
            "-vf",
            "select='not(mod(n,10))',scale=80:44,format=gray",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-",
        )
    )
    thumbs = np.frombuffer(data, "uint8").reshape(-1, 80 * 44)
    return [
        round(i * 10 / FPS, 3)
        for i, frame in enumerate(thumbs)
        if np.quantile(frame, 0.98) < 9 and frame.std() < 6
    ]
