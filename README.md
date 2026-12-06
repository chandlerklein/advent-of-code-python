# Advent of Code (Python)

## Setup

1. Sync the `uv` environment:
   ```fish
   uv sync
   ```
2. Copy `.env.example` to `.env` and set your Advent of Code session cookie:
   ```fish
   cp .env.example .env
   ```
   You can find the `session` cookie in your browser's DevTools under **Application / Storage → Cookies → `https://adventofcode.com`**. Alternatively, export `AOC_SESSION` in your shell environment.

> Both `.env` and `inputs/` are gitignored so session cookies and puzzle inputs are never committed.

## Usage

Activate the virtual environment once in fish if you want to omit `uv run`:

```fish
source .venv/bin/activate.fish
```

### Commands

All commands accept optional `[year] [day]` arguments:
- Omit `year` to default to the current year (e.g., `aoc 1`).
- Omit both during Dec 1–12 to default to today (e.g., `aoc`). Years 2015–2024 support days 1–25; 2025+ support days 1–12.

```fish
# Scaffold solutions/<year>/day<DD>.py and download inputs/<year>/day<DD>.txt
uv run aoc new 1
uv run aoc new 2025 1

# Run a solution (default command; `aoc run` is also valid)
uv run aoc 1
uv run aoc 2025 1
uv run aoc run 1

# Download & cache a puzzle input without running a solution
uv run aoc get 1
uv run aoc get 1 --force
```

### Writing Solutions

Solutions live in `solutions/<year>/day<DD>.py` and receive the exact UTF-8 puzzle input as `data: str`:

```python
def part1(data: str):
    lines = data.splitlines()
    ...


def part2(data: str):
    ...
```

You can also import the helpers directly in standalone scripts:

```python
from aoc import get_input, get_lines

raw = get_input(2026, 1)
lines = get_lines(2026, 1)
```

## Tests

```fish
uv run python -m unittest discover -s tests -v
```
