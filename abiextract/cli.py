"""Command line entry point for abiextract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .abi import EVENT, AbiEntry, AbiError, load_abi, select_entries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="abiextract",
        description="Print function selectors and event topics from a compiled ABI JSON file.",
    )
    parser.add_argument("abi", type=Path, help="path to the ABI JSON file")
    parser.add_argument(
        "--selectors",
        action="store_true",
        help="only show 4-byte function selectors",
    )
    parser.add_argument(
        "--events",
        action="store_true",
        help="only show 32-byte event topics",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="keep entries whose name contains this text",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="write JSON instead of text lines",
    )
    return parser


def render_text(entries: Sequence[AbiEntry]) -> str:
    lines = []
    for entry in entries:
        if entry.kind == EVENT:
            lines.append("{} {}".format(entry.signature, entry.topic))
        else:
            lines.append("{} {}".format(entry.signature, entry.selector))
    return "\n".join(lines)


def render_json(entries: Sequence[AbiEntry]) -> str:
    return json.dumps([entry.to_dict() for entry in entries], indent=2)


def run(args: argparse.Namespace) -> int:
    try:
        entries = load_abi(args.abi)
    except AbiError as exc:
        print("abiextract: {}".format(exc), file=sys.stderr)
        return 1
    show_functions = args.selectors or not args.events
    show_events = args.events or not args.selectors
    chosen = select_entries(
        entries,
        functions=show_functions,
        events=show_events,
        name=args.name,
    )
    if not chosen:
        print("abiextract: no matching entries in {}".format(args.abi), file=sys.stderr)
        return 1
    print(render_json(chosen) if args.as_json else render_text(chosen))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
