"""Dataset generation and validation, intentionally without algorithm execution."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .data import canonical_bytes, load_dataset, save_dataset
from .fixtures import tiny
from .generate import generate
from .judge import validate_truth


def _git(args: list[str]) -> str | None:
    try:
        result = subprocess.run(["git", *args], capture_output=True, text=True,
                                check=True, timeout=5)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generate_cmd = commands.add_parser("generate", help="create one immutable dataset folder")
    generate_cmd.add_argument("size", choices=["tiny", "1000", "5000"])
    generate_cmd.add_argument("--seed", type=int, default=20261020)
    generate_cmd.add_argument("--output", type=Path, required=True)
    check_cmd = commands.add_parser("validate", help="check hashes, counts and exhaustive truth")
    check_cmd.add_argument("folder", type=Path)
    check_cmd.add_argument("--record", type=Path, help="new JSON record path; never overwritten")
    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            start = time.perf_counter()
            corpus, truth, recipe = tiny() if args.size == "tiny" else generate(int(args.size), args.seed)
            manifest = save_dataset(args.output, corpus, truth, recipe=recipe)
            print(json.dumps({"operation": "generate", "folder": str(args.output),
                              "memory_count": len(corpus.memories), "task_count": len(corpus.tasks),
                              "seconds": round(time.perf_counter() - start, 6),
                              "public_sha256": manifest["public_sha256"]}, ensure_ascii=False))
            return 0
        start = time.perf_counter()
        corpus, truth, manifest = load_dataset(args.folder)
        validate_truth(corpus, truth)
        report = {"operation": "validate", "status": "passed", "folder": str(args.folder),
                  "memory_count": len(corpus.memories), "task_count": len(corpus.tasks),
                  "proof_count": sum(map(len, truth["proofs"].values())),
                  "public_sha256": manifest["public_sha256"],
                  "truth_sha256": manifest["truth_sha256"],
                  "seconds": round(time.perf_counter() - start, 6),
                  "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                  "python": platform.python_version(), "git_sha": _git(["rev-parse", "HEAD"]),
                  "git_status": _git(["status", "--short"]),
                  "recipe": manifest["recipe"]}
        if args.record:
            args.record.parent.mkdir(parents=True, exist_ok=True)
            with args.record.open("xb") as stream:
                stream.write(canonical_bytes(report))
        print(json.dumps(report, ensure_ascii=False))
        return 0
    except (ValueError, FileNotFoundError, FileExistsError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

