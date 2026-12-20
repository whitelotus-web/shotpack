"""Command line interface for shotpack."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import assemble, parse, prompt_pack, shots_json, subtitles_srt, validate


def _load(path: str):
    script = parse(Path(path).read_text(encoding="utf-8"))
    problems = validate(script)
    return script, problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="shotpack",
        description="Write structured AI-film scripts, export Veo/Flow "
                    "prompt packs and shot lists, and assemble shot clips "
                    "into a finished video with ffmpeg.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="check a .shotfilm script")
    p.add_argument("script")

    p = sub.add_parser("prompts", help="export a prompt pack (Markdown)")
    p.add_argument("script")
    p.add_argument("--target", choices=["veo", "flow", "generic"],
                   default="veo")
    p.add_argument("-o", "--output")

    p = sub.add_parser("shots", help="export the shot list as JSON")
    p.add_argument("script")
    p.add_argument("-o", "--output")

    p = sub.add_parser("subtitles", help="export dialogue subtitles (.srt)")
    p.add_argument("script")
    p.add_argument("-o", "--output")

    p = sub.add_parser("assemble",
                       help="join shot-01.mp4, shot-02.mp4, ... into a film")
    p.add_argument("script")
    p.add_argument("--clips", required=True,
                   help="folder containing shot-01.mp4, shot-02.mp4, ...")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--burn-subtitles", action="store_true",
                   help="burn dialogue subtitles into the video")

    args = parser.parse_args(argv)
    try:
        script, problems = _load(args.script)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "validate":
        if problems:
            for problem in problems:
                print(f"- {problem}")
            return 1
        print(f"OK: {script.title} — {len(script.scenes)} scene(s), "
              f"{len(script.shots)} shot(s), "
              f"{script.total_duration:g}s total")
        return 0

    if problems:
        for problem in problems:
            print(f"warning: {problem}", file=sys.stderr)

    if args.command == "assemble":
        try:
            out = assemble(script, Path(args.clips), Path(args.output),
                           burn_subtitles=args.burn_subtitles)
        except (FileNotFoundError, Exception) as exc:  # ffmpeg errors too
            print(f"error: {exc}", file=sys.stderr)
            return 1
        print(f"Wrote {out} (+ {out.with_suffix('.srt')})")
        return 0

    text = {"prompts": lambda: prompt_pack(script, args.target),
            "shots": lambda: shots_json(script),
            "subtitles": lambda: subtitles_srt(script)}[args.command]()
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"Wrote {args.output}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
