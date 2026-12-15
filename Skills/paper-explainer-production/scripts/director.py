"""Resolve editorial evidence before choosing treatments. Record choices transactionally."""

from media import *
import sqlite3, hashlib, random
from collections import Counter
from contextlib import closing

SECTIONS = ("hook", "body", "cta")
EVENTS = {"click", "typing", "success", "paper", "slide", "message", "error", "tap"}
PALETTES = [
    ("E6DDBE", "76263D"),
    ("F2E9D4", "AB422F"),
    ("E4D8C6", "474F79"),
    ("DED6B4", "344E49"),
]


def build(board, mode, history, job):
    board = Path(board).resolve()
    data = read(board)
    inventory_path = board.parent / data["inventory"] if "inventory" in data else None
    inv = read(inventory_path) if inventory_path else {}
    paths = {
        k: str((inventory_path.parent / v).resolve())
        for k, v in inv.get("sources", {}).items()
    }
    paths.update(
        {
            k: str((board.parent / v).resolve())
            for k, v in data.get("sources", {}).items()
        }
    )
    meta = {k: probe(p) for k, p in paths.items()}
    transcripts = {
        k: read(inventory_path.parent / v["transcript"])
        for k, v in inv.get("media", {}).items()
        if v.get("transcript")
    }
    templates = {
        t["id"]: t
        for p in sorted((ROOT / "templates").rglob("*.json"))
        for t in [read(p)]
    }
    roles = list(SECTIONS) if mode == "full" else [mode]
    seen = []
    shots = []
    offset = 0
    for raw in data["beats"]:
        role = raw["section"]
        if role not in SECTIONS:
            raise ValueError(f"Unknown section {role}")
        if role not in roles:
            continue
        s = dict(raw)
        k, a, b = window(s, paths, meta, "video")
        if not s.get("why", "").strip():
            raise ValueError("Each beat needs observable evidence in why")
        for spec in [s] + ([s["other"]] if "other" in s else []):
            if "crop" in spec:
                x, y, w, h = spec["crop"]
                if not (
                    0 <= x < 1
                    and 0 <= y < 1
                    and w > 0
                    and h > 0
                    and x + w <= 1.000001
                    and y + h <= 1.000001
                ):
                    raise ValueError(f"Invalid crop {spec['crop']}")
        if "other" in s:
            window(s["other"], paths, meta, "video")
        if "audio" not in s:
            s["audio"] = (
                {x: s[x] for x in ("source", "in", "out")}
                if has(meta[k], "audio")
                else None
            )
        sec = b - a
        if s["audio"]:
            ak, aa, ab = window(s["audio"], paths, meta, "audio")
            sec = ab - aa
            if ak in transcripts and "words" not in s:
                s["words"] = [
                    dict(
                        text=w["word"],
                        at=max(0, w["start"] - aa),
                        end=min(sec, w["end"] - aa),
                    )
                    for seg in transcripts[ak]
                    for w in seg.get("words", [])
                    if aa <= 0.5 * (w["start"] + w["end"]) < ab
                ]
        frames = round(sec * FPS)
        if frames < 2:
            raise ValueError("Beat too short")
        for e in s.get("events", []):
            if (
                e["kind"] not in EVENTS
                or not e.get("evidence")
                or not 0 <= e["at"] < frames / FPS
            ):
                raise ValueError(f"Invalid event {e}")
        last = 0
        for w in s.get("words", []):
            if (
                not w["text"].strip()
                or not last - 0.005 <= w["at"] < w["end"] <= sec + 0.025
            ):
                raise ValueError(f"Invalid word timing {w}")
            last = w["end"]
        for key in ("start_view", "end_view"):
            if key in s:
                x, y, z = s[key]
                if not (0 <= x <= 1 and 0 <= y <= 1 and 1 <= z <= 1.9):
                    raise ValueError(f"Invalid view {s[key]}")
        if s.get("position", "top-left") not in (
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
        ):
            raise ValueError("Invalid overlay position")
        if s.get("captions", "none") not in ("none", "paper", "lower", "upper"):
            raise ValueError("Invalid caption treatment")
        s.update(
            frame=offset,
            frames=frames,
            hero=role not in seen or bool(s.get("hero") or s.get("template")),
        )
        if role not in seen:
            seen.append(role)
        offset += frames
        shots.append(s)
    if seen != roles or [roles.index(s["section"]) for s in shots] != sorted(
        roles.index(s["section"]) for s in shots
    ):
        raise ValueError(f"Expected contiguous sections {roles}")
    Path(history).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(history, timeout=30)) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS picks (job TEXT PRIMARY KEY, signature TEXT, choices TEXT)"
        )
        db.execute("BEGIN IMMEDIATE")
        sig = hashlib.sha256(
            (
                json.dumps(shots, sort_keys=True)
                + mode
                + json.dumps(paths, sort_keys=True)
            ).encode()
        ).hexdigest()
        old = db.execute(
            "SELECT signature,choices FROM picks WHERE job=?", (job,)
        ).fetchone()
        recent = [
            json.loads(v[0])
            for v in db.execute(
                "SELECT choices FROM picks WHERE job!=? ORDER BY rowid DESC LIMIT 8",
                (job,),
            )
        ]
        if old and old[0] == sig:
            choices = json.loads(old[1])
        else:
            rng = random.Random(job + sig)
            counts = Counter()
            for rank, rec in enumerate(recent):
                for value in set(rec["ids"]):
                    counts[value] += 8 - rank
            palette = min(
                [i for i in range(4) if not recent or i != recent[0]["palette"]],
                key=lambda i: (
                    sum(8 - j for j, r in enumerate(recent) if r["palette"] == i),
                    rng.random(),
                ),
            )
            ids = []
            for s in shots:
                if not s["hero"]:
                    ids.append("screen")
                    continue
                eligible = [
                    t["id"]
                    for t in templates.values()
                    if t["section"] == s["section"]
                    and all(s.get(key) for key in t["requires"])
                ]
                if s.get("template") and s["template"] not in eligible:
                    raise ValueError(f"Ineligible template {s['template']}")
                if not eligible:
                    raise ValueError(
                        f"No supported {s['section']} treatment. Supply the evidence fields."
                    )
                last_ids = set(recent[0]["ids"]) if recent else set()
                fresh = [name for name in eligible if name not in last_ids]
                choice = s.get("template") or min(
                    fresh or eligible, key=lambda t: (counts[t], rng.random())
                )
                counts[choice] += 8
                ids.append(choice)
            choices = dict(palette=palette, ids=ids)
            db.execute(
                "INSERT OR REPLACE INTO picks VALUES (?,?,?)",
                (job, sig, json.dumps(choices)),
            )
        db.commit()
    for s, i in zip(shots, choices["ids"]):
        s["template"] = i
        s["layout"] = templates[i]["layout"] if i != "screen" else "screen"
    return dict(
        version=1,
        job=job,
        mode=mode,
        sources=paths,
        shots=shots,
        frames=offset,
        palette=PALETTES[choices["palette"]],
        fps=FPS,
    )
