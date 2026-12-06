"""Command-line interface for Advent of Code input fetching and solution running."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from aoc.inputs import (
    AocInputError,
    find_repo_root,
    get_input,
    get_input_path,
    max_day_for_year,
    validate_year_day,
)
from aoc.runner import create_solution, run_solution

COMMANDS = {"run", "new", "get"}


def _parse_int(value: str, label: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Expected an integer for {label}, got {value!r}.") from exc


def resolve_year_day(
    date_args: Sequence[str],
    *,
    today: date | None = None,
) -> tuple[int, int]:
    """Resolve optional [year] [day] arguments.

    - 0 args: today's (year, day) during Dec 1-12 (or Dec 1-25 for pre-2025 years)
    - 1 arg:  (current_year, day)
    - 2 args: (year, day)
    """
    current_date = today or date.today()
    if len(date_args) == 0:
        max_day = max_day_for_year(current_date.year)
        if current_date.month == 12 and 1 <= current_date.day <= max_day:
            return current_date.year, current_date.day
        raise ValueError(
            "Specify a day (e.g., 'aoc 1' or 'aoc 2025 1'); "
            f"omitting the day only defaults to today during Dec 1-{max_day}."
        )
    if len(date_args) == 1:
        year = current_date.year
        day = _parse_int(date_args[0], "day")
        validate_year_day(year, day)
        return year, day
    if len(date_args) == 2:
        year = _parse_int(date_args[0], "year")
        day = _parse_int(date_args[1], "day")
        validate_year_day(year, day)
        return year, day

    raise ValueError("Expected at most two date arguments: [year] [day].")


def format_elapsed(elapsed_ms: float) -> str:
    """Format an elapsed duration in milliseconds followed by microseconds."""
    elapsed_us = elapsed_ms * 1000.0
    return f"{elapsed_ms:.2f} ms / {elapsed_us:.0f} µs"


def _display_path(path: Path) -> str:
    root = find_repo_root()
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aoc",
        description="Run Advent of Code solutions and manage puzzle inputs.",
        epilog=(
            "Examples:\n"
            "  aoc 1             Run day 1 of the current year\n"
            "  aoc 2025 1        Run 2025 day 1\n"
            "  aoc               Run today's puzzle (Dec 1-12)\n"
            "  aoc new 1         Create solutions/<year>/day01.py and fetch input\n"
            "  aoc get 1         Download and cache inputs/<year>/day01.txt\n"
            "  aoc get 1 --force Re-download and overwrite cached input"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser(
        "run",
        help="Run a solution (default command)",
    )
    run_parser.add_argument(
        "date_args",
        nargs="*",
        metavar="[year] [day]",
        help="Optional year and day (defaults to current year, and today in Dec).",
    )
    run_parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download the puzzle input before running.",
    )

    new_parser = subparsers.add_parser(
        "new",
        help="Create a solution stub and fetch its puzzle input",
    )
    new_parser.add_argument(
        "date_args",
        nargs="*",
        metavar="[year] [day]",
        help="Optional year and day (defaults to current year, and today in Dec).",
    )

    get_parser = subparsers.add_parser(
        "get",
        help="Download and cache a puzzle input",
    )
    get_parser.add_argument(
        "date_args",
        nargs="*",
        metavar="[year] [day]",
        help="Optional year and day (defaults to current year, and today in Dec).",
    )
    get_parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if the input is already cached.",
    )

    return parser


def _normalize_argv(argv: Sequence[str]) -> list[str]:
    args = list(argv)
    if not args:
        return ["run"]
    if args[0] in {"-h", "--help"} or args[0] in COMMANDS:
        return args
    return ["run", *args]


def main(
    argv: Sequence[str] | None = None,
    *,
    today: date | None = None,
    solutions_dir: Path | None = None,
    cache_dir: Path | None = None,
    env_path: Path | None = None,
) -> int:
    """Entry point for the `aoc` CLI."""
    raw_argv = sys.argv[1:] if argv is None else argv
    parser = _build_parser()
    parsed = parser.parse_args(_normalize_argv(raw_argv))

    try:
        year, day = resolve_year_day(parsed.date_args, today=today)

        if parsed.command == "get":
            input_path = get_input_path(year, day, cache_dir=cache_dir)
            was_cached = input_path.is_file()
            get_input(
                year,
                day,
                force=parsed.force,
                cache_dir=cache_dir,
                env_path=env_path,
            )
            status = "Cached" if (was_cached and not parsed.force) else "Fetched"
            print(f"{status} {_display_path(input_path)}")
            return 0

        if parsed.command == "new":
            solution_path, created = create_solution(
                year, day, solutions_dir=solutions_dir
            )
            if created:
                print(f"Created {_display_path(solution_path)}")
            else:
                print(f"Already exists: {_display_path(solution_path)}")

            input_path = get_input_path(year, day, cache_dir=cache_dir)
            was_cached = input_path.is_file()
            try:
                get_input(year, day, cache_dir=cache_dir, env_path=env_path)
            except AocInputError as exc:
                print(f"Warning: {exc}", file=sys.stderr)
            else:
                status = "Cached" if was_cached else "Fetched"
                print(f"{status} {_display_path(input_path)}")
            return 0

        if parsed.command == "run":
            results = run_solution(
                year,
                day,
                solutions_dir=solutions_dir,
                cache_dir=cache_dir,
                force=parsed.force,
                env_path=env_path,
            )
            print(f"{year} Day {day:02d}")
            for label, key in (("Part 1", "part1"), ("Part 2", "part2")):
                entry = results.get(key)
                if entry is None:
                    print(f"  {label}: (skipped)")
                else:
                    answer, elapsed_ms = entry
                    print(f"  {label}: {answer} ({format_elapsed(elapsed_ms)})")
            return 0

    except (AocInputError, FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    return 0
