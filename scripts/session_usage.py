#!/usr/bin/env python3
"""Print the time and the tokens a Claude Code session used in a time range, as the fields of the blog's record_work.

Usage: session_usage.py --since DATE-TIME [--until DATE-TIME] [--session ID]

The range is [since, until): a second run with --since set to the last endedDate neither overlaps nor counts a call twice.
Until is now when left out. The session is the one that runs the script, from CLAUDE_CODE_SESSION_ID.

It reads the session's transcript and those of its subagents, and sends nothing. Only ids, times, numbers and model names
are printed, never a text of the transcript. Waits of 2 minutes or more inside the range are named on stderr. The transcript format is internal to Claude Code and may change.

Exit code: 0 with JSON on stdout, 1 with a reason on stderr, 2 for wrong arguments.
"""
import argparse
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Neighbouring records this far apart or more are a wait, not work.
IDLE_SECONDS = 120
# A call is written when it ends, a moment after its timestamps.
SETTLE_SECONDS = 1.0
# An error message Claude Code writes itself, not a model call.
SYNTHETIC = "<synthetic>"

TOKENS = {
    "outputTokens": "output_tokens",
    "cacheReadTokens": "cache_read_input_tokens",
    "cacheWriteTokens": "cache_creation_input_tokens",
    "uncachedInputTokens": "input_tokens",
}


class Stop(Exception):
    """There is nothing to record. The message is a fixed text."""


def parse_time(text):
    """Epoch seconds of a date-time with an offset. Python 3.9 reads neither Z nor an offset without a colon."""
    text = re.sub(r"[Zz]$", "+00:00", text)
    text = re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", text)
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError("no offset")
    return value.timestamp()


def whole_second(text):
    try:
        value = parse_time(text)
    except ValueError:
        raise argparse.ArgumentTypeError("needs a date-time with an offset, such as 2027-01-01T09:00:00+09:00") from None
    if value != int(value):
        raise argparse.ArgumentTypeError("needs whole seconds")
    return int(value)


def format_time(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).astimezone().isoformat()


def transcripts(config, session):
    """The session's files: its own, and one for each subagent."""
    projects = Path(config) / "projects"
    own = sorted(projects.glob(f"*/{session}.jsonl"))
    if not own:
        raise Stop("no transcript of this session")
    return own + sorted(projects.glob(f"*/{session}/subagents/**/*.jsonl"))


def read_usage(message):
    usage = message["usage"]
    counts = {name: usage.get(key) or 0 for name, key in TOKENS.items()}
    if not all(type(count) is int and count >= 0 for count in counts.values()):
        raise ValueError("not a count")
    return counts


def read_records(paths):
    """The times of the work, the model calls by id, and the number of lines that could not be read."""
    times, calls, broken = [], {}, 0
    for path in paths:
        with open(path, "rb") as lines:
            for line in lines:
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    # The other types are bookkeeping; some are written while nobody works.
                    if record.get("type") not in ("user", "assistant"):
                        continue
                    at = parse_time(record["timestamp"])
                    if record["type"] == "assistant" and record["message"]["model"] != SYNTHETIC:
                        add_call(calls, record["message"], at)
                    times.append(at)
                except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
                    broken += 1
    return sorted(times), calls, broken


def add_call(calls, message, at):
    """A call is one line for each of its content blocks, all with the usage of the whole call."""
    call_id, model, counts = message["id"], message["model"], read_usage(message)
    if not isinstance(call_id, str) or not isinstance(model, str):
        raise TypeError("not a text")
    call = calls.setdefault(call_id, {"model": model, "at": at, "counts": counts})
    call["at"] = max(call["at"], at)
    call["counts"] = {name: max(count, counts[name]) for name, count in call["counts"].items()}


def active_seconds(times):
    gaps = (later - earlier for earlier, later in zip(times, times[1:]))
    return int(sum(gap for gap in gaps if gap < IDLE_SECONDS))


def waits(times):
    """The end of the work before each wait, and the start of the work after it. Ranges cut there lose no record."""
    return [(math.floor(earlier) + 1, math.floor(later)) for earlier, later in zip(times, times[1:])
            if later - earlier >= IDLE_SECONDS]


def sum_usage(calls):
    models = {}
    for call in calls:
        # A model name has no spaces; anything else is not printed.
        model = call["model"] if re.fullmatch(r"[\w.:/@\[\]-]{1,100}", call["model"], re.ASCII) else "unknown"
        item = models.setdefault(model, {"model": model, "callCount": 0, **dict.fromkeys(TOKENS, 0)})
        item["callCount"] += 1
        for name, count in call["counts"].items():
            item[name] += count
    return [models[model] for model in sorted(models)]


def summarize(session, times, calls, since, until):
    if not times:
        raise Stop("no records of this session in the range")
    # A call belongs to the range it ended in.
    usage = sum_usage(call for call in calls.values() if since <= call["at"] < until)
    if not usage:
        raise Stop("no model calls of this session in the range")
    return {
        "sessionId": session,
        "startedDate": format_time(math.floor(times[0])),
        # Above the last record, so the next range starts after it.
        "endedDate": format_time(math.floor(times[-1]) + 1),
        "activeSeconds": active_seconds(times),
        "usage": usage,
    }


def main(argv, env, now=time.time, sleep=time.sleep):
    parser = argparse.ArgumentParser(description="Time and tokens of a Claude Code session, for record_work.")
    parser.add_argument("--since", required=True, type=whole_second, help="start, with an offset")
    parser.add_argument("--until", type=whole_second, help="end, with an offset; now when left out")
    parser.add_argument("--session", default=env.get("CLAUDE_CODE_SESSION_ID", ""), help="the running session when left out")
    args = parser.parse_args(argv)

    current = math.floor(now())
    until = current if args.until is None else min(args.until, current)
    try:
        if not re.fullmatch(r"[A-Za-z0-9-]{1,100}", args.session):
            raise Stop("no session id, CLAUDE_CODE_SESSION_ID is not set; give --session")
        if args.since >= until:
            raise Stop("the range is empty, since is not before until")
        if until == current:
            sleep(SETTLE_SECONDS)
        config = env.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
        times, calls, broken = read_records(transcripts(config, args.session))
        if broken:
            print(f"Note: {broken} unreadable lines were skipped.", file=sys.stderr)
        times = [at for at in times if args.since <= at < until]
        result = summarize(args.session, times, calls, args.since, until)
        for start, end in waits(times):
            print(f"Note: nothing happened from {format_time(start)} to {format_time(end)}.", file=sys.stderr)
    except Stop as stop:
        print(f"Nothing to record: {stop}.", file=sys.stderr)
        return 1
    except OSError:
        print("Nothing to record: the transcript could not be read.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ))
