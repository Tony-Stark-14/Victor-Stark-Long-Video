from director import build
from visuals import shot
from sound import render
from qa import assess
from media import *
import argparse, shutil, fcntl


def run(mode):
    p = argparse.ArgumentParser()
    p.add_argument("board", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--take", help="job identity for a new variation")
    p.add_argument("--history", type=Path, help="shared SQLite style history")
    p.add_argument("--music", type=Path)
    p.add_argument("--sfx-dir", type=Path, help="local optional sound pack with sfx_manifest.json")
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with (out / ".edit.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        history = args.history
        if history is None:
            for folder in (
                Path.home() / "Library/Application Support/Paper Explainer Editor",
                ROOT.parent / ".paper-explainer-history",
                out,
            ):
                try:
                    folder.mkdir(parents=True, exist_ok=True)
                    with tempfile.NamedTemporaryFile(dir=folder):
                        pass
                    history = folder / "history.sqlite"
                    break
                except OSError:
                    continue
        edl = build(args.board, mode, history, mode + ":" + (args.take or str(out)))
        edl["music"] = str(args.music.resolve()) if args.music else None
        with tempfile.TemporaryDirectory(dir=out) as temp:
            t = Path(temp)
            parts = [
                shot(s, edl["sources"], edl["palette"], t, i)
                for i, s in enumerate(edl["shots"])
            ]
            (t / "list.txt").write_text(
                "".join("file '" + d.name + "'\n" for d in parts)
            )
            audio, events = render(edl, t, edl["music"], args.sfx_dir)
            candidate = t / "final_video.mp4"
            call(
                ff(
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    t / "list.txt",
                    "-i",
                    audio,
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-c",
                    "copy",
                    "-movflags",
                    "+faststart",
                    candidate,
                )
            )
            write(t / "decisions.json", edl)
            ok = assess(candidate, edl, t, events)
            if not ok:
                shutil.copy2(t / "qa_report.md", out / "qa_failed.md")
                raise SystemExit("Technical QA failed. See qa_failed.md")
            for old in out.glob("qa-*.jpg"):
                old.unlink()
            for name in [
                "decisions.json",
                "sound-events.json",
                *[d.name for d in sorted(t.glob("qa-*.jpg"))],
                "qa_report.md",
                "final_video.mp4",
            ]:
                os.replace(t / name, out / name)
    print(out / "final_video.mp4")
