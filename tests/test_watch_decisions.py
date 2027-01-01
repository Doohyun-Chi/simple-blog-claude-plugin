"""Run: python3 -m unittest discover -s tests -v"""
import contextlib
import io
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "watch_decisions.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPT.parent))
import watch_decisions  # noqa: E402

KEY = "fake-test-key"


def event(id, channel, action="APPROVE", status="DECIDED", decision=7, **more):
    return dict(id=id, issueId=3, decisionId=decision, action=action, channel=channel, status=status, **more)


class FakeBlog:
    """Answers the steps in order and repeats the last one. A step is a list of events, a status, or raw bytes."""

    def __init__(self, *steps, port=0, location=None):
        self.requests = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                step = steps[min(len(fake.requests), len(steps) - 1)]
                fake.requests.append((self.path, self.headers.get("Authorization")))
                status, body = 200, step
                if isinstance(step, int):
                    status, body = step, b"SERVER TEXT"
                elif isinstance(step, list):
                    after = int(self.path.rsplit("=", 1)[1])
                    last = max([e["id"] for e in step], default=0)
                    body = json.dumps({"events": [e for e in step if e["id"] > after], "lastEventId": last}).encode()
                self.send_response(status)
                if location:
                    self.send_header("Location", location)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", port), Handler)
        self.port = self.server.server_port
        self.base = f"http://127.0.0.1:{self.port}"
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class WatchTest(unittest.TestCase):
    def blog(self, *steps, **options):
        blog = FakeBlog(*steps, **options)
        self.addCleanup(blog.close)
        return blog

    def run_watch(self, base, slug="a-post", after="10", duration=0.3, **env):
        out, err = io.StringIO(), io.StringIO()
        env = {"BLOG_MCP_KEY": KEY, "BLOG_BASE_URL": base, **env}
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = watch_decisions.main([slug, after], env, interval=0.05, duration=duration)
        for text in (out.getvalue(), err.getvalue()):
            self.assertNotIn(KEY, text)
            self.assertNotIn("SERVER TEXT", text)
        self.assertEqual("", err.getvalue())
        return code, out.getvalue().splitlines()

    def test_answer_on_the_web(self):
        blog = self.blog([], [event(11, "MCP", "CREATE"), event(12, "WEB"), event(13, "MCP", "APPLY", "APPLIED")])
        code, lines = self.run_watch(blog.base)
        self.assertEqual(0, code)
        self.assertEqual(
            ["event=12 issue=3 decision=7 action=APPROVE channel=WEB status=DECIDED", "Answered. cursor=13"], lines)
        self.assertEqual(("/mcp/v1/post/a-post/decision-events?after=10", f"Bearer {KEY}"), blog.requests[0])

    def test_console_answer_and_nulls(self):
        blog = self.blog([event(11, "CONSOLE", "CREATE", None, None)])
        self.assertEqual(
            (0, ["event=11 issue=3 decision=none action=CREATE channel=CONSOLE status=none", "Answered. cursor=11"]),
            self.run_watch(blog.base))

    def test_only_mcp_events_move_the_cursor_silently(self):
        blog = self.blog([event(11, "MCP"), event(12, "MCP", "SYNC")])
        self.assertEqual((0, ["No answer in time. cursor=12"]), self.run_watch(blog.base))
        self.assertTrue(blog.requests[0][0].endswith("after=10"))
        self.assertTrue(blog.requests[1][0].endswith("after=12"))

    def test_no_answer_in_time(self):
        started = time.monotonic()
        self.assertEqual((0, ["No answer in time. cursor=10"]), self.run_watch(self.blog([]).base))
        self.assertLess(time.monotonic() - started, 2)

    def test_statuses_that_stop_at_once(self):
        for status in (400, 401, 403, 404):
            with self.subTest(status):
                blog = self.blog(status)
                code, lines = self.run_watch(blog.base)
                self.assertEqual((1, 1, 1), (code, len(lines), len(blog.requests)))
                self.assertIn(str(status), lines[0])

    def test_server_goes_down_and_comes_back(self):
        blog = FakeBlog([])
        port, results = blog.port, []
        thread = threading.Thread(target=lambda: results.append(self.run_watch(blog.base, duration=10)))
        thread.start()
        while not blog.requests:
            time.sleep(0.01)
        blog.close()
        time.sleep(0.4)
        self.blog(503, 503, [event(11, "WEB", "REVOKE", "REVOKED")], port=port)
        thread.join(10)
        code, lines = results[0]
        self.assertEqual(0, code)
        self.assertEqual(3, len(lines), lines)
        self.assertIn("cannot be reached", lines[0])
        self.assertIn("action=REVOKE", lines[1])
        self.assertEqual("Answered. cursor=11", lines[2])

    def test_unreachable_until_the_end(self):
        code, lines = self.run_watch(self.blog(502).base)
        self.assertEqual(0, code)
        self.assertEqual(2, len(lines))
        self.assertEqual("No answer in time. The last try could not reach the blog. cursor=10", lines[1])

    def test_redirect_is_not_followed(self):
        target = self.blog([event(11, "WEB")])
        code, lines = self.run_watch(self.blog(302, location=target.base).base)
        self.assertEqual((1, ["Stopped: unexpected HTTP status 302."]), (code, lines))
        self.assertEqual([], target.requests)

    def test_server_text_is_never_printed(self):
        odd = event(11, "WEB", "SERVER TEXT", "SERVER TEXT", title="SERVER TEXT")
        _, lines = self.run_watch(self.blog([odd]).base)
        self.assertIn("action=UNKNOWN channel=WEB status=UNKNOWN", lines[0])
        for body in (b"SERVER TEXT", b"[]", b'{"events":[{"id":"SERVER TEXT"}]}', b'{"events":null}',
                     json.dumps({"events": [event(11, "SERVER TEXT")]}).encode()):
            with self.subTest(body):
                code, lines = self.run_watch(self.blog(body).base)
                self.assertEqual((1, 1), (code, len(lines)))

    def test_slug_is_encoded_once(self):
        blog = self.blog([event(11, "WEB")])
        self.run_watch(blog.base, slug="글/a?b")
        self.assertEqual("/mcp/v1/post/%EA%B8%80%2Fa%3Fb/decision-events?after=10", blog.requests[0][0])

    def test_bad_settings_send_nothing(self):
        blog = self.blog([])
        for env in ({"BLOG_MCP_KEY": ""}, {"BLOG_MCP_KEY": KEY + "\nX: y"}, {"BLOG_MCP_KEY": KEY + "키"}):
            with self.subTest(env):
                code, lines = self.run_watch(blog.base, **env)
                self.assertEqual(1, code)
                self.assertIn("BLOG_MCP_KEY", lines[0])
        for base in ("http://blog.chidoo.me", "http://localhost@example.com", "http://localhost.example.com",
                     "ftp://localhost", "localhost:8080", "http://localhost:x"):
            with self.subTest(base):
                code, lines = self.run_watch(base)
                self.assertEqual(1, code)
                self.assertIn("BLOG_BASE_URL", lines[0])
        for after in ("-1", "x", ""):
            self.assertEqual(1, self.run_watch(blog.base, after=after)[0])
        self.assertEqual([], blog.requests)

    def test_check_prints_only_whether_the_key_is_set(self):
        for env, expected in (({"BLOG_MCP_KEY": KEY}, "set\n"), ({"BLOG_MCP_KEY": " "}, "unset\n"), ({}, "unset\n")):
            with self.subTest(expected), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(0, watch_decisions.main(["--check"], env))
                self.assertEqual(expected, out.getvalue())

    def test_as_a_process(self):
        """The real entry point. The proxy in the environment must not get the key of a plain http request."""
        proxy = self.blog(500)
        blog = self.blog([event(11, "WEB")])
        env = {**os.environ, "BLOG_MCP_KEY": KEY, "BLOG_BASE_URL": blog.base, "http_proxy": proxy.base, "no_proxy": ""}
        done = subprocess.run([sys.executable, str(SCRIPT), "a-post", "10"], env=env, capture_output=True, text=True,
                              timeout=20)
        self.assertEqual((0, ""), (done.returncode, done.stderr))
        self.assertTrue(done.stdout.endswith("Answered. cursor=11\n"))
        self.assertEqual([], proxy.requests)


if __name__ == "__main__":
    unittest.main()
