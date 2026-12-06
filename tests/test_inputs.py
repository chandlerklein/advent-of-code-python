"""Unit tests for Advent of Code input fetching, caching, runner, and CLI."""

from __future__ import annotations

import io
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

from aoc import (
    InputFetchError,
    SessionNotFoundError,
    create_solution,
    get_input,
    get_input_path,
    get_lines,
    run_solution,
)
from aoc.cli import format_elapsed, resolve_year_day
from aoc.cli import main as cli_main
from aoc.inputs import USER_AGENT, get_session


class _FakeHTTPResponse:
    def __init__(self, body: str) -> None:
        self._payload = body.encode("utf-8")

    def read(self) -> bytes:
        return self._payload

    def __enter__(self) -> _FakeHTTPResponse:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


class SessionResolutionTests(unittest.TestCase):
    def test_precedence_explicit_over_env_and_dotenv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text("AOC_SESSION=from_dotenv\n", encoding="utf-8")

            with patch.dict(os.environ, {"AOC_SESSION": "from_env"}, clear=False):
                self.assertEqual(
                    get_session(session="from_arg", env_path=env_file),
                    "from_arg",
                )
                self.assertEqual(get_session(env_path=env_file), "from_env")

    def test_dotenv_parsing_quotes_export_comments_and_session_prefix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(
                "# Comment line\n"
                "OTHER=ignored\n"
                'export AOC_SESSION="session=abc123token"\n',
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(get_session(env_path=env_file), "abc123token")

    def test_missing_session_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            with patch.dict(os.environ, {}, clear=True):
                with self.assertRaises(SessionNotFoundError):
                    get_session(env_path=env_file)


class InputFetchingTests(unittest.TestCase):
    def test_cache_miss_fetches_writes_utf8_and_cache_hit_skips_network(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "inputs"
            seen_requests = []

            def fake_urlopen(request, timeout=30):
                seen_requests.append(request)
                return _FakeHTTPResponse("  line1\nline2 — utf8\n")

            with patch("urllib.request.urlopen", side_effect=fake_urlopen):
                first = get_input(
                    2026,
                    1,
                    session="secret_cookie_value",
                    cache_dir=cache_dir,
                )
                second = get_input(
                    2026,
                    1,
                    session="secret_cookie_value",
                    cache_dir=cache_dir,
                )

            self.assertEqual(first, "  line1\nline2 — utf8\n")
            self.assertEqual(second, first)
            self.assertEqual(len(seen_requests), 1)
            req = seen_requests[0]
            self.assertEqual(req.full_url, "https://adventofcode.com/2026/day/1/input")
            self.assertEqual(req.get_header("Cookie"), "session=secret_cookie_value")
            self.assertEqual(req.get_header("User-agent"), USER_AGENT)

            cached_file = get_input_path(2026, 1, cache_dir=cache_dir)
            self.assertEqual(cached_file, cache_dir / "2026" / "day01.txt")
            self.assertEqual(cached_file.read_text(encoding="utf-8"), first)

    def test_force_bypasses_cache_and_updates_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "inputs"
            path = get_input_path(2026, 2, cache_dir=cache_dir)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("stale\n", encoding="utf-8")

            with patch(
                "urllib.request.urlopen",
                return_value=_FakeHTTPResponse("fresh\n"),
            ) as mock_open:
                result = get_input(
                    2026,
                    2,
                    force=True,
                    session="tok",
                    cache_dir=cache_dir,
                )

            self.assertEqual(result, "fresh\n")
            self.assertEqual(mock_open.call_count, 1)
            self.assertEqual(path.read_text(encoding="utf-8"), "fresh\n")

    def test_get_lines_preserves_leading_whitespace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "inputs"
            path = get_input_path(2026, 5, cache_dir=cache_dir)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("    [D]\n[N] [C]\n", encoding="utf-8")

            lines = get_lines(2026, 5, cache_dir=cache_dir)
            self.assertEqual(lines, ["    [D]", "[N] [C]"])

    def test_invalid_year_and_day(self) -> None:
        with self.assertRaises(ValueError):
            get_input_path(2014, 1)
        with self.assertRaises(ValueError):
            get_input_path(2024, 0)
        with self.assertRaises(ValueError):
            get_input_path(2024, 26)
        # 2015-2024 have days 1-25
        self.assertTrue(get_input_path(2024, 25).name == "day25.txt")

        # 2025+ have days 1-12
        self.assertTrue(get_input_path(2025, 12).name == "day12.txt")
        self.assertTrue(get_input_path(2026, 12).name == "day12.txt")
        with self.assertRaises(ValueError):
            get_input_path(2025, 13)
        with self.assertRaises(ValueError):
            get_input_path(2026, 13)
        with self.assertRaises(ValueError):
            get_input_path(2026, 0)

    def test_http_errors_have_helpful_messages_and_never_leak_cookie(self) -> None:
        secret = "super_secret_session_12345"
        for status, expected_phrase in (
            (400, "invalid or expired"),
            (500, "invalid or expired"),
            (404, "not be unlocked"),
        ):
            with self.subTest(status=status):
                with tempfile.TemporaryDirectory() as tmp:
                    cache_dir = Path(tmp) / "inputs"
                    http_err = urllib.error.HTTPError(
                        url="https://adventofcode.com/2026/day/1/input",
                        code=status,
                        msg="Error",
                        hdrs=None,
                        fp=None,
                    )
                    with patch("urllib.request.urlopen", side_effect=http_err):
                        with self.assertRaises(InputFetchError) as ctx:
                            get_input(2026, 1, session=secret, cache_dir=cache_dir)

                    message = str(ctx.exception)
                    self.assertIn(expected_phrase, message)
                    self.assertNotIn(secret, message)


class RunnerAndCliTests(unittest.TestCase):
    def test_format_elapsed(self) -> None:
        self.assertEqual(format_elapsed(1.234), "1.23 ms / 1234 µs")
        self.assertEqual(format_elapsed(0.423), "0.42 ms / 423 µs")

    def test_resolve_year_day_defaults(self) -> None:
        dec5 = date(2026, 12, 5)
        self.assertEqual(resolve_year_day([], today=dec5), (2026, 5))
        self.assertEqual(resolve_year_day(["1"], today=dec5), (2026, 1))
        self.assertEqual(resolve_year_day(["2025", "12"], today=dec5), (2025, 12))
        self.assertEqual(resolve_year_day(["2024", "25"], today=dec5), (2024, 25))

        # 2025+ only default to today through Dec 12
        self.assertEqual(resolve_year_day([], today=date(2026, 12, 12)), (2026, 12))
        with self.assertRaises(ValueError):
            resolve_year_day([], today=date(2026, 12, 13))

        # Pre-2025 years still allow Dec 1-25
        self.assertEqual(resolve_year_day([], today=date(2024, 12, 25)), (2024, 25))

        jan10 = date(2026, 1, 10)
        with self.assertRaises(ValueError):
            resolve_year_day([], today=jan10)
        self.assertEqual(resolve_year_day(["3"], today=jan10), (2026, 3))

    def test_create_solution_does_not_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            solutions_dir = Path(tmp) / "solutions"
            path, created = create_solution(2026, 1, solutions_dir=solutions_dir)
            self.assertTrue(created)
            self.assertEqual(path, solutions_dir / "2026" / "day01.py")

            path.write_text("def part1(data: str):\n    return 99\n", encoding="utf-8")
            path2, created2 = create_solution(2026, 1, solutions_dir=solutions_dir)
            self.assertFalse(created2)
            self.assertEqual(path2, path)
            self.assertIn("return 99", path.read_text(encoding="utf-8"))

    def test_run_solution_passes_raw_utf8_and_skips_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            solutions_dir = Path(tmp) / "solutions"
            cache_dir = Path(tmp) / "inputs"

            sol_path = solutions_dir / "2026" / "day01.py"
            sol_path.parent.mkdir(parents=True, exist_ok=True)
            sol_path.write_text(
                "def part1(data: str):\n"
                "    return sum(int(x) for x in data.splitlines())\n\n"
                "def part2(data: str):\n"
                "    pass\n",
                encoding="utf-8",
            )

            inp_path = get_input_path(2026, 1, cache_dir=cache_dir)
            inp_path.parent.mkdir(parents=True, exist_ok=True)
            inp_path.write_text("10\n20\n12\n", encoding="utf-8")

            results = run_solution(
                2026,
                1,
                solutions_dir=solutions_dir,
                cache_dir=cache_dir,
            )
            self.assertIsNotNone(results["part1"])
            assert results["part1"] is not None
            self.assertEqual(results["part1"][0], 42)
            self.assertIsNone(results["part2"])

    def test_cli_new_get_and_default_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            solutions_dir = tmp_path / "solutions"
            cache_dir = tmp_path / "inputs"
            env_file = tmp_path / ".env"
            env_file.write_text("AOC_SESSION=test_token\n", encoding="utf-8")

            dec5 = date(2026, 12, 5)

            with patch.dict(os.environ, {}, clear=True):
                with patch(
                    "urllib.request.urlopen",
                    return_value=_FakeHTTPResponse("1\n2\n3\n"),
                ):
                    out = io.StringIO()
                    with redirect_stdout(out):
                        code = cli_main(
                            ["new", "1"],
                            today=dec5,
                            solutions_dir=solutions_dir,
                            cache_dir=cache_dir,
                            env_path=env_file,
                        )
                    self.assertEqual(code, 0)
                    self.assertIn("Created", out.getvalue())
                    self.assertIn("Fetched", out.getvalue())

                # `aoc get 1` should report cache hit without calling urlopen
                out = io.StringIO()
                with redirect_stdout(out):
                    code = cli_main(
                        ["get", "1"],
                        today=dec5,
                        solutions_dir=solutions_dir,
                        cache_dir=cache_dir,
                        env_path=env_file,
                    )
                self.assertEqual(code, 0)
                self.assertIn("Cached", out.getvalue())

                # Implement part1 and run via default `aoc 1` and explicit `aoc run 1`
                (solutions_dir / "2026" / "day01.py").write_text(
                    "def part1(data: str):\n"
                    "    return len(data.splitlines())\n",
                    encoding="utf-8",
                )
                for argv in (["1"], ["run", "2026", "1"]):
                    out = io.StringIO()
                    with redirect_stdout(out):
                        code = cli_main(
                            argv,
                            today=dec5,
                            solutions_dir=solutions_dir,
                            cache_dir=cache_dir,
                            env_path=env_file,
                        )
                    self.assertEqual(code, 0)
                    output = out.getvalue()
                    self.assertIn("2026 Day 01", output)
                    self.assertRegex(output, r"Part 1: 3 \(\d+\.\d{2} ms / \d+ µs\)")
                    self.assertIn("Part 2: (skipped)", output)

    def test_cli_new_warns_but_keeps_file_when_session_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            solutions_dir = tmp_path / "solutions"
            cache_dir = tmp_path / "inputs"
            env_file = tmp_path / ".env"

            out = io.StringIO()
            err = io.StringIO()
            with patch.dict(os.environ, {}, clear=True):
                with redirect_stdout(out), redirect_stderr(err):
                    code = cli_main(
                        ["new", "2026", "1"],
                        solutions_dir=solutions_dir,
                        cache_dir=cache_dir,
                        env_path=env_file,
                    )
            self.assertEqual(code, 0)
            self.assertTrue((solutions_dir / "2026" / "day01.py").is_file())
            self.assertIn("Warning:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
