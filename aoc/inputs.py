"""Download and locally cache Advent of Code puzzle inputs."""

from __future__ import annotations

import os
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

FIRST_AOC_YEAR = 2015
TWELVE_DAY_START_YEAR = 2025
MAX_DAY_LEGACY = 25
MAX_DAY_MODERN = 12
INPUT_URL_TEMPLATE = "https://adventofcode.com/{year}/day/{day}/input"
USER_AGENT = "https://github.com/chandlerklein/advent-of-code-python"
SESSION_ENV_VAR = "AOC_SESSION"


class AocInputError(RuntimeError):
    """Base error for Advent of Code input operations."""


class SessionNotFoundError(AocInputError):
    """Raised when no Advent of Code session cookie can be found."""


class InputFetchError(AocInputError):
    """Raised when downloading a puzzle input fails."""


def find_repo_root() -> Path:
    """Locate the repository root by searching upward for pyproject.toml."""
    current = Path(__file__).resolve().parent
    for directory in (current, *current.parents):
        if (directory / "pyproject.toml").is_file():
            return directory
    return Path.cwd()


def max_day_for_year(year: int) -> int:
    """Return the final puzzle day for a given Advent of Code year (12 since 2025, 25 before)."""
    return MAX_DAY_MODERN if year >= TWELVE_DAY_START_YEAR else MAX_DAY_LEGACY


def validate_year_day(year: int, day: int) -> None:
    """Validate an Advent of Code year and day."""
    if year < FIRST_AOC_YEAR:
        raise ValueError(f"Year must be >= {FIRST_AOC_YEAR}, got {year}.")
    max_day = max_day_for_year(year)
    if not 1 <= day <= max_day:
        raise ValueError(f"Day must be between 1 and {max_day} for {year}, got {day}.")


def _parse_env_file(env_path: Path) -> dict[str, str]:
    """Parse a minimal .env file into key/value pairs using stdlib only."""
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            continue

        key, raw_value = line.split("=", 1)
        key = key.strip()
        value = raw_value.strip()

        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()

        if key:
            values[key] = value

    return values


def _normalize_session(raw_session: str) -> str:
    """Strip whitespace and any accidental 'session=' prefix."""
    cleaned = raw_session.strip()
    if cleaned.startswith("session="):
        cleaned = cleaned[len("session=") :].strip()
    return cleaned


def get_session(
    *,
    session: str | None = None,
    env_path: Path | None = None,
) -> str:
    """Resolve the Advent of Code session cookie.

    Precedence:
    1. Explicit `session` argument
    2. `AOC_SESSION` environment variable
    3. `AOC_SESSION` in `<repo_root>/.env`
    """
    candidates = [
        session,
        os.environ.get(SESSION_ENV_VAR),
        _parse_env_file(env_path or (find_repo_root() / ".env")).get(SESSION_ENV_VAR),
    ]
    for candidate in candidates:
        if candidate:
            normalized = _normalize_session(candidate)
            if normalized:
                return normalized

    raise SessionNotFoundError(
        f"Missing {SESSION_ENV_VAR}. Set it in your environment or in a gitignored .env file "
        "(see .env.example)."
    )


def get_input_path(
    year: int,
    day: int,
    *,
    cache_dir: Path | None = None,
) -> Path:
    """Return the local cache path for a puzzle input."""
    validate_year_day(year, day)
    base_dir = cache_dir if cache_dir is not None else (find_repo_root() / "inputs")
    return base_dir / str(year) / f"day{day:02d}.txt"


def _write_atomic(path: Path, text: str) -> None:
    """Atomically write UTF-8 text to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(text)
        tmp_path.replace(path)
    except Exception:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def _fetch_input(year: int, day: int, session: str) -> str:
    """Download a puzzle input from adventofcode.com as UTF-8 text."""
    url = INPUT_URL_TEMPLATE.format(year=year, day=day)
    request = urllib.request.Request(
        url,
        headers={
            "Cookie": f"session={session}",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        code = exc.code
        reason = exc.reason
        exc.close()
        if code in {400, 500}:
            raise InputFetchError(
                f"Failed to fetch {year} day {day} (HTTP {code}). "
                f"Your {SESSION_ENV_VAR} cookie may be invalid or expired."
            ) from exc
        if code == 404:
            raise InputFetchError(
                f"Input for {year} day {day} was not found (HTTP 404). "
                "The puzzle may not be unlocked yet."
            ) from exc
        raise InputFetchError(
            f"Failed to fetch {year} day {day} (HTTP {code}: {reason})."
        ) from exc
    except urllib.error.URLError as exc:
        raise InputFetchError(
            f"Network error while fetching {year} day {day}: {exc.reason}"
        ) from exc


def get_input(
    year: int,
    day: int,
    *,
    force: bool = False,
    session: str | None = None,
    cache_dir: Path | None = None,
    env_path: Path | None = None,
) -> str:
    """Return the exact UTF-8 puzzle input, caching it locally on first fetch."""
    path = get_input_path(year, day, cache_dir=cache_dir)
    if path.is_file() and not force:
        return path.read_text(encoding="utf-8")

    token = get_session(session=session, env_path=env_path)
    text = _fetch_input(year, day, token)
    _write_atomic(path, text)
    return text


def get_lines(
    year: int,
    day: int,
    *,
    force: bool = False,
    session: str | None = None,
    cache_dir: Path | None = None,
    env_path: Path | None = None,
) -> list[str]:
    """Return the puzzle input split into lines without stripping leading whitespace."""
    return get_input(
        year,
        day,
        force=force,
        session=session,
        cache_dir=cache_dir,
        env_path=env_path,
    ).splitlines()
