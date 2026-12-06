"""Scaffold and run Advent of Code Python solutions."""

from __future__ import annotations

import importlib.util
import time
from pathlib import Path

from aoc.inputs import find_repo_root, get_input, validate_year_day

SOLUTION_TEMPLATE = """\
def part1(data: str):
    pass


def part2(data: str):
    pass
"""


def get_solution_path(
    year: int,
    day: int,
    *,
    solutions_dir: Path | None = None,
) -> Path:
    """Return the path for a solution file."""
    validate_year_day(year, day)
    base_dir = (
        solutions_dir if solutions_dir is not None else (find_repo_root() / "solutions")
    )
    return base_dir / str(year) / f"day{day:02d}.py"


def create_solution(
    year: int,
    day: int,
    *,
    solutions_dir: Path | None = None,
) -> tuple[Path, bool]:
    """Create a solution stub file if it does not already exist.

    Returns (path, created).
    """
    path = get_solution_path(year, day, solutions_dir=solutions_dir)
    if path.exists():
        return path, False

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(SOLUTION_TEMPLATE, encoding="utf-8")
    return path, True


def run_solution(
    year: int,
    day: int,
    *,
    solutions_dir: Path | None = None,
    cache_dir: Path | None = None,
    force: bool = False,
    session: str | None = None,
    env_path: Path | None = None,
) -> dict[str, tuple[object, float] | None]:
    """Load and execute part1 and part2 for a given year and day."""
    solution_path = get_solution_path(year, day, solutions_dir=solutions_dir)
    if not solution_path.is_file():
        raise FileNotFoundError(
            f"Solution not found: {solution_path}. Run 'aoc new {year} {day}' to create it."
        )

    data = get_input(
        year,
        day,
        force=force,
        session=session,
        cache_dir=cache_dir,
        env_path=env_path,
    )

    module_name = f"aoc_solution_{year}_day{day:02d}"
    spec = importlib.util.spec_from_file_location(module_name, solution_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load solution module from {solution_path}.")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    results: dict[str, tuple[object, float] | None] = {}
    for part_name in ("part1", "part2"):
        func = getattr(module, part_name, None)
        if not callable(func):
            results[part_name] = None
            continue

        start = time.perf_counter()
        answer = func(data)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        results[part_name] = None if answer is None else (answer, elapsed_ms)

    return results
