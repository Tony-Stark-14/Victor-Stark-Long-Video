"""Freeze a candidate and copy only approved video bytes into delivery."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_verified(source, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as original, target.open("xb") as result:
        try:
            shutil.copyfileobj(original, result)
            result.flush()
            if sha256(target) != expected:
                raise ValueError("Copied file does not match the expected SHA-256")
        except BaseException:
            target.unlink()
            raise


def check(video, verdict_file, report):
    data = json.loads(verdict_file.read_text(encoding="utf-8"))
    digest = sha256(video)
    if data["candidate_sha256"] != digest:
        raise ValueError("QA verdict is for different video bytes")
    if not report.stat().st_size or data["report_sha256"] != sha256(report):
        raise ValueError("The QA report is empty or does not match its digest")
    verdict = data["verdict"]
    if verdict not in {"pass", "needs_edits", "partial"}:
        raise ValueError("Unknown verdict")
    coverage = data["coverage"]
    expected = {
        "video": {"complete", "partial"},
        "audio": {"complete", "partial", "not_applicable"},
        "editorial": {"complete", "partial"},
    }
    if any(coverage[key] not in values for key, values in expected.items()):
        raise ValueError("Invalid coverage")
    if not isinstance(data["findings"], list):
        raise ValueError("Findings must be a list")
    ids = set()
    blockers = []
    for finding in data["findings"]:
        identifier = finding["id"]
        start, end = finding["start_sec"], finding["end_sec"]
        if (
            not isinstance(identifier, str) or not identifier.strip() or identifier in ids
            or type(start) not in (float, int) or type(end) not in (float, int)
            or not math.isfinite(start) or not math.isfinite(end) or not 0 <= start <= end
            or finding["severity"] not in {"critical", "major", "minor"}
            or type(finding["blocking"]) is not bool
            or (finding["severity"] == "critical" and not finding["blocking"])
            or any(not isinstance(finding[k], str) or not finding[k].strip() for k in ("evidence", "fix"))
        ):
            raise ValueError(f"Invalid or duplicate finding {identifier!r}")
        ids.add(identifier)
        if finding["blocking"]:
            blockers.append(identifier)
    if verdict == "needs_edits" and not blockers:
        raise ValueError("A needs_edits verdict requires a finding that blocks delivery")
    if verdict == "pass" and (blockers or "partial" in coverage.values()):
        raise ValueError("A pass requires complete applicable coverage and zero blockers")
    return verdict, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("freeze", "check", "deliver"):
        command = commands.add_parser(name)
        command.add_argument("video", type=Path)
        if name != "freeze":
            command.add_argument("verdict", type=Path)
            command.add_argument("report", type=Path)
        if name != "check":
            command.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            if not args.video.stat().st_size:
                raise ValueError("The candidate file is empty")
            digest = sha256(args.video)
            copy_verified(args.video, args.destination, digest)
            print(digest)
            return 0
        verdict, digest = check(args.video, args.verdict, args.report)
        if args.command == "deliver":
            if verdict != "pass":
                raise ValueError(f"Delivery requires a pass. QA status is {verdict}")
            copy_verified(args.video, args.destination, digest)
        print(f"{verdict} {digest}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
