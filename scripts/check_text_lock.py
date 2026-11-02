#!/usr/bin/env python3
"""Compare actual production text with a user-evidenced lock; no dependencies."""
import json
import sys


def normalized(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return "".join(text.split())


def indexed(items):
    if not isinstance(items, list) or not items:
        raise ValueError("turns must be a nonempty list")
    result = {}
    for item in items:
        key = item.get("id")
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("missing or duplicate turn id")
        result[key] = item
    return result


def validate(lock, candidate):
    errors = []
    if lock.get("schemaVersion") != 1 or not lock.get("revision"):
        raise ValueError("unsupported schema or missing lock revision")
    if candidate.get("lockRevision") != lock["revision"]:
        errors.append("stale or missing lockRevision")
    expected, actual = indexed(lock.get("turns")), indexed(candidate.get("turns"))
    if expected.keys() != actual.keys():
        errors.append("missing or extra turn IDs")
    for key, turn in expected.items():
        if turn.get("status") != "approved" or not turn.get("evidence"):
            errors.append(f"{key}: missing explicit wording approval/evidence")
        channels = turn.get("channels")
        if not isinstance(channels, dict) or not channels:
            raise ValueError(f"{key}: missing locked channels")
        values = actual.get(key, {}).get("channels", {})
        if not isinstance(values, dict):
            raise ValueError(f"{key}: invalid candidate channels")
        if channels.keys() != values.keys():
            errors.append(f"{key}: missing or extra channels")
        for name, rule in channels.items():
            target = normalized(rule["text"])
            if not target:
                raise ValueError(f"{key}/{name}: empty locked text")
            value = normalized(values.get(name, ""))
            if value != target:
                errors.append(f"{key}/{name}: unauthorized text difference")
            for rejected in rule.get("rejected", []):
                prohibited = normalized(rejected["text"])
                if not prohibited or not rejected.get("evidence"):
                    raise ValueError(f"{key}/{name}: invalid rejection record")
                if prohibited in value:
                    errors.append(f"{key}/{name}: rejected wording reused")
    return errors


def main():
    if len(sys.argv) != 3:
        print("usage: check_text_lock.py LOCK.json ACTUAL_INPUT.json", file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1], encoding="utf-8") as stream:
            lock = json.load(stream)
        with open(sys.argv[2], encoding="utf-8") as stream:
            candidate = json.load(stream)
        errors = validate(lock, candidate)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2
    for error in errors:
        print(f"BLOCKED: {error}", file=sys.stderr)
    if errors:
        return 1
    print(f"PASS: {len(lock['turns'])} turns match user text lock {lock['revision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
