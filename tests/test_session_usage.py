"""Run: python3 -m unittest discover -s tests -v"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "session_usage.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT.parent))
import session_usage  # noqa: E402

SESSION = "11111111-aaaa-bbbb-cccc-000000000001"
BASE = 1_790_000_000  # 2026-09-21T14:13:20Z
SECRET = "SECRET TEXT"


def stamp(offset):
    return datetime.fromtimestamp(BASE + offset, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def user(at):
    return {"type": "user", "timestamp": stamp(at), "message": {"content": SECRET}}


def call(at, id, model="claude-a", out=10, read=100, write=20, new=3):
    usage = {"input_tokens": new, "output_tokens": out, "cache_read_input_tokens": read,
             "cache_creation_input_tokens": write}
    return {"type": "assistant", "timestamp": stamp(at),
            "message": {"id": id, "model": model, "content": [{"text": SECRET}], "usage": usage}}


class UsageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name)

    def write(self, *records, path=f"{SESSION}.jsonl", project="-a-project"):
        file = self.config / "projects" / project / path
        file.parent.mkdir(parents=True, exist_ok=True)
        lines = [line if isinstance(line, bytes) else json.dumps(line).encode() for line in records]
        file.write_bytes(b"\n".join(lines) + b"\n")

    def run_script(self, since=0, until=None, now=10_000, env=None, args=()):
        out, err = io.StringIO(), io.StringIO()
        argv = ["--since", since if isinstance(since, str) else stamp(since), *args]
        if until is not None:
            argv += ["--until", stamp(until)]
        env = {"CLAUDE_CONFIG_DIR": str(self.config), "CLAUDE_CODE_SESSION_ID": SESSION} if env is None else env
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = session_usage.main(argv, env, now=lambda: BASE + now, sleep=lambda seconds: None)
            except SystemExit as stop:
                code = stop.code
        self.assertNotIn(SECRET, out.getvalue() + err.getvalue())
        self.assertEqual(code == 0, bool(out.getvalue()))
        return code, json.loads(out.getvalue() or "null"), err.getvalue()

    def seconds(self, text):
        value = datetime.fromisoformat(text)
        self.assertIsNotNone(value.tzinfo)
        self.assertEqual(0, value.microsecond)
        return int(value.timestamp()) - BASE

    def test_fields_and_a_call_on_several_lines(self):
        self.write(user(10.5), call(20, "m1"), call(21, "m1"), call(22.2, "m1"), user(30), call(40.7, "m2"),
                   call(41, "m3", model="claude-b", out=7))
        code, result, err = self.run_script()
        self.assertEqual((0, ""), (code, err))
        self.assertEqual(["sessionId", "startedDate", "endedDate", "activeSeconds", "usage"], list(result))
        self.assertEqual((SESSION, 10, 42, 30), (result["sessionId"], self.seconds(result["startedDate"]),
                                                 self.seconds(result["endedDate"]), result["activeSeconds"]))
        self.assertEqual([
            {"model": "claude-a", "callCount": 2, "outputTokens": 20, "cacheReadTokens": 200, "cacheWriteTokens": 40,
             "uncachedInputTokens": 6},
            {"model": "claude-b", "callCount": 1, "outputTokens": 7, "cacheReadTokens": 100, "cacheWriteTokens": 20,
             "uncachedInputTokens": 3}], result["usage"])

    def test_two_minutes_without_a_record_are_a_wait(self):
        self.write(user(0), call(119.9, "m1"), user(239.9), call(250, "m2"), {"type": "system", "timestamp": stamp(300)},
                   user(365), call(5000, "m3"))
        _, result, err = self.run_script()
        # 0-119.9 and 239.9-365 count; the system record in between changes nothing.
        self.assertEqual(119 + 10 + 115 + 1, result["activeSeconds"])
        self.assertEqual(2, err.count("Note: nothing happened from"))
        self.assertLessEqual(result["activeSeconds"],
                             self.seconds(result["endedDate"]) - self.seconds(result["startedDate"]))

    def test_cut_at_a_wait_loses_nothing(self):
        self.write(user(0), call(10.4, "m1"), user(500.9), call(510, "m2"))
        _, whole, err = self.run_script()
        start, end = err.split(" from ")[1].strip().rstrip(".").split(" to ")
        self.assertEqual((11, 500), (self.seconds(start), self.seconds(end)))
        _, before, _ = self.run_script(until=11)
        _, after, _ = self.run_script(since=end)
        self.assertEqual(whole["activeSeconds"], before["activeSeconds"] + after["activeSeconds"])
        self.assertEqual([1, 1], [part["usage"][0]["callCount"] for part in (before, after)])

    def test_the_next_range_neither_overlaps_nor_counts_twice(self):
        records = [record for i in range(40) for record in
                   (user(i * 7.3), call(i * 7.3 + 2.95, f"m{i}"), call(i * 7.3 + 4.1, f"m{i}"))]
        self.write(*records)
        since, count, ended = 0, 0, 0
        for now in (30, 31, 95, 180.5, 400):
            code, result, _ = self.run_script(since=since, now=now)
            if code:
                continue
            self.assertGreaterEqual(self.seconds(result["startedDate"]), ended)
            ended = self.seconds(result["endedDate"])
            self.assertLessEqual(ended, now)
            count += result["usage"][0]["callCount"]
            since = result["endedDate"]
        self.assertEqual(40, count)

    def test_a_call_across_the_cut_belongs_to_the_range_it_ended_in(self):
        self.write(user(0), call(5, "m1"), call(95, "m2"), call(105, "m2"))
        self.assertEqual(1, self.run_script(until=100)[1]["usage"][0]["callCount"])
        self.assertEqual(1, self.run_script(since=100)[1]["usage"][0]["callCount"])

    def test_subagents_are_included_and_other_sessions_are_not(self):
        self.write(user(0), call(10, "m1"), user(300))
        self.write(user(11), call(100, "s1"), call(200, "s2"), path=f"{SESSION}/subagents/agent-x.jsonl")
        self.write(call(150, "s3"), path=f"{SESSION}/subagents/more/agent-y.jsonl")
        self.write(call(50, "o1"), path="22222222-aaaa-bbbb-cccc-000000000002.jsonl")
        _, result, err = self.run_script()
        self.assertEqual((4, 300, ""), (result["usage"][0]["callCount"], result["activeSeconds"], err))

    def test_broken_lines_are_counted_and_skipped(self):
        odd = call(12, "m9")
        odd["message"]["usage"]["output_tokens"] = SECRET
        self.write(user(0), b'{"type":"assistant", "' + SECRET.encode(), b"\xff\xfe", b"[]", b'{"type":"user"}', odd,
                   {"type": "brand-new", "text": SECRET}, call(10, "m1"), call(11, "e", model="<synthetic>"),
                   call(13, "m2", model=SECRET))
        code, result, err = self.run_script()
        self.assertEqual((0, "Note: 5 unreadable lines were skipped.\n"), (code, err))
        self.assertEqual([("claude-a", 1), ("unknown", 1)], [(u["model"], u["callCount"]) for u in result["usage"]])

    def test_nothing_to_record(self):
        self.assertIn("no transcript", self.run_script()[2])
        self.write(user(0), call(10, "m1"), user(500))
        for options, reason in (({"since": 600}, "no records"), ({"since": 400}, "no model calls"),
                                ({"since": 50, "until": 50}, "the range is empty"), ({"env": {}}, "no session id"),
                                ({"args": ["--session", "../x"]}, "no session id")):
            with self.subTest(reason):
                code, result, err = self.run_script(**options)
                self.assertEqual((1, None), (code, result))
                self.assertIn(f"Nothing to record: {reason}", err)

    def test_times_need_an_offset_and_whole_seconds(self):
        self.write(user(0), call(10, "m1"))
        for text in ("2026-09-21T14:13:20", "yesterday", "2026-09-21T14:13:20.5Z"):
            self.assertEqual(2, self.run_script(since=text)[0])
        for text in ("2026-09-21T23:13:20+0900", "2026-09-21T23:13:20+09:00", "2026-09-21T14:13:20Z"):
            self.assertEqual(0, self.run_script(since=text)[0])

    def test_as_a_process(self):
        self.write(user(-1000), call(-990, "m1"))
        env = {**os.environ, "CLAUDE_CONFIG_DIR": str(self.config), "CLAUDE_CODE_SESSION_ID": SESSION}
        done = subprocess.run([sys.executable, str(SCRIPT), "--since", stamp(-2000), "--until", stamp(0)], env=env,
                              capture_output=True, text=True, timeout=20)
        self.assertEqual((0, ""), (done.returncode, done.stderr), done.stderr)
        self.assertEqual(10, json.loads(done.stdout)["activeSeconds"])


if __name__ == "__main__":
    unittest.main()
