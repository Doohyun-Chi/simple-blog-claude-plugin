#!/usr/bin/env python3
"""Wait for a person's answer to a decision of a blog post, then exit.

Usage: watch_decisions.py SLUG AFTER
       watch_decisions.py --check     prints "set" or "unset" for BLOG_MCP_KEY, and sends nothing

Made for Claude Code's Monitor tool: every line on stdout wakes the agent and goes into its context. So only ids, known
enum values and fixed texts are printed, never a text from the server, and never the key.

Environment:
  BLOG_MCP_KEY   the blog MCP access key (required)
  BLOG_BASE_URL  the blog's address, https://blog.chidoo.me when unset. Plain http only for localhost.

Exit code: 0 for an answer or no answer in time, 1 when the script cannot watch.
"""
import http.client
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://blog.chidoo.me"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
INTERVAL = 30.0
# Monitor kills a watch at 30 minutes. Ending a little earlier lets the last line, with the cursor, get out.
DURATION = 30 * 60 - 30.0
REQUEST_TIMEOUT = 10.0
MAX_BODY = 1024 * 1024

ACTIONS = ("CREATE", "APPROVE", "REVOKE", "APPLY", "SYNC")
CHANNELS = ("WEB", "CONSOLE", "MCP")
STATUSES = ("PENDING", "DECIDED", "APPLIED", "REVOKED", "OPINION")

STOP_REASONS = {
    400: "400, the cursor was refused",
    401: "401, BLOG_MCP_KEY is missing or not current",
    404: "404, no such architecture post or no right to edit it",
}


class Stop(Exception):
    """Watching cannot go on. The message is a fixed text, safe to print."""


class Retry(Exception):
    """This try failed, the next one may not."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def say(*lines):
    print("\n".join(lines), flush=True)


def read_key(env):
    key = env.get("BLOG_MCP_KEY", "").strip()
    if not key:
        raise Stop("BLOG_MCP_KEY is not set")
    # http.client would put a bad header value into its error message.
    if not re.fullmatch(r"[!-~]+", key):
        raise Stop("BLOG_MCP_KEY has a character a key cannot have")
    return key


def read_base(env):
    try:
        url = urllib.parse.urlsplit(env.get("BLOG_BASE_URL", "").strip() or DEFAULT_BASE)
        host, _ = url.hostname, url.port
    except ValueError:
        raise Stop("BLOG_BASE_URL is not a valid address") from None
    if not host or url.scheme not in ("http", "https") or "@" in url.netloc or url.query or url.fragment:
        raise Stop("BLOG_BASE_URL is not a valid address")
    if url.scheme == "http" and host not in LOCAL_HOSTS:
        raise Stop("BLOG_BASE_URL must be https, plain http is only for localhost")
    return f"{url.scheme}://{url.netloc}{url.path.rstrip('/')}"


def build_opener(base):
    handlers = [NoRedirect()]
    if base.startswith("http:"):
        # A proxy from the environment would see the key in plain text.
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers)


def fetch(opener, base, slug, after, key):
    url = f"{base}/mcp/v1/post/{urllib.parse.quote(slug, safe='')}/decision-events?after={after}"
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    request.add_unredirected_header("Authorization", f"Bearer {key}")
    try:
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            if response.status != 200:
                raise Stop(f"unexpected HTTP status {response.status}")
            body = response.read(MAX_BODY + 1)
    except urllib.error.HTTPError as error:
        error.close()
        if error.code >= 500 or error.code in (408, 429):
            raise Retry from None
        raise Stop(STOP_REASONS.get(error.code, f"unexpected HTTP status {error.code}")) from None
    except (OSError, http.client.HTTPException) as error:
        if isinstance(getattr(error, "reason", error), ssl.SSLCertVerificationError):
            raise Stop("the TLS certificate could not be verified") from None
        raise Retry from None
    return parse_events(body)


def parse_events(body):
    def is_id(value):
        return type(value) is int and value >= 0

    unexpected = Stop("the server's answer does not have the expected shape")
    if len(body) > MAX_BODY:
        raise unexpected
    try:
        events = json.loads(body)["events"]
        for event in events:
            if not (is_id(event["id"]) and is_id(event["issueId"]) and event["channel"] in CHANNELS):
                raise unexpected
            if not (event["decisionId"] is None or is_id(event["decisionId"])):
                raise unexpected
            event["action"], event["status"]
    except (ValueError, KeyError, TypeError, RecursionError):
        raise unexpected from None
    return events


def known(value, values):
    if value is None:
        return "none"
    return value if value in values else "UNKNOWN"


def describe(event):
    decision = "none" if event["decisionId"] is None else event["decisionId"]
    return (
        f"event={event['id']} issue={event['issueId']} decision={decision}"
        f" action={known(event['action'], ACTIONS)} channel={event['channel']}"
        f" status={known(event['status'], STATUSES)}"
    )


def watch(slug, cursor, key, base, interval, duration):
    opener = build_opener(base)
    deadline = time.monotonic() + duration
    told_failure = False
    while True:
        try:
            events = fetch(opener, base, slug, cursor, key)
            failed = False
        except Retry:
            events = []
            failed = True
            if not told_failure:
                told_failure = True
                say("The blog cannot be reached for now. Still trying, nothing to do.")
        # Only events that were seen move the cursor, so none can be skipped.
        cursor = max([cursor] + [event["id"] for event in events])
        answers = [event for event in events if event["channel"] != "MCP"]
        if answers:
            say(*map(describe, answers), f"Answered. cursor={cursor}")
            return
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            note = " The last try could not reach the blog." if failed else ""
            say(f"No answer in time.{note} cursor={cursor}")
            return
        time.sleep(min(interval, remaining))


def main(argv, env, interval=INTERVAL, duration=DURATION):
    if argv == ["--check"]:
        say("set" if env.get("BLOG_MCP_KEY", "").strip() else "unset")
        return 0
    try:
        if len(argv) != 2 or not argv[0] or not re.fullmatch(r"[0-9]{1,18}", argv[1]):
            raise Stop("usage: watch_decisions.py SLUG AFTER, where AFTER is an event id or 0")
        watch(argv[0], int(argv[1]), read_key(env), read_base(env), interval, duration)
        return 0
    except Stop as stop:
        say(f"Stopped: {stop}.")
    except Exception as error:
        # Monitor does not show stderr, and a traceback could hold a text from the server.
        say(f"Stopped: unexpected {type(error).__name__}.")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:], os.environ))
    except KeyboardInterrupt:
        sys.exit(130)
