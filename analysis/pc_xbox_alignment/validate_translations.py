#!/usr/bin/env python3
"""Validate translated Xbox text units against their frozen batch sources."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALIGN = ROOT / "analysis/pc_xbox_alignment"
JOBS = ALIGN / "jobs"
OUT = ALIGN / "translated"
sys.path.insert(0, str(ROOT / "analysis/vendor"))
from opencc import OpenCC

CC = OpenCC("t2s")
TAG_CODE_RE = re.compile(r"\[(\d{2})([^\]]*)\]")
KANA_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30fa\u30fc-\u30ff]")
FMT_RE = re.compile(r"%(?:\d+\$)?[sd]")


def split_prefix(s: str) -> tuple[str, str]:
    """Separate the non-visible leading control marker, if present."""
    for marker in ("%00", "[00"):
        if s.startswith(marker):
            return marker, s[len(marker) :]
    m = re.match(r"^(\d{2})(?![0-9])", s)
    if m:
        return m.group(1), s[2:]
    return "", s


def normalize_newlines(s: str) -> str:
    return s.replace("\r\n", "\n").replace("\r", "\n")


def tag_codes(s: str) -> collections.Counter:
    return collections.Counter(m.group(1) for m in TAG_CODE_RE.finditer(s))


def read_batch(number: int) -> tuple[Path, list[dict]]:
    path = JOBS / f"batch_{number:02d}.json"
    if not path.is_file():
        raise FileNotFoundError(path)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError(f"unexpected batch shape: {path}")
    return path, data


def read_output(number: int):
    path = OUT / f"batch_{number:02d}.json"
    if not path.is_file():
        return None, f"missing output file: {path}"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return None, f"cannot parse JSON: {exc}"
    if isinstance(data, dict):
        if data.get("batch") not in (None, f"batch_{number:02d}.json"):
            return None, f"wrong batch field: {data.get('batch')!r}"
        data = data.get("translations")
    if not isinstance(data, list):
        return None, "top-level must be an object with translations[] or a list"
    return data, None


def validate_unit(expected: dict, actual) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []
    uid = expected["unit_id"]
    if not isinstance(actual, dict):
        return [f"{uid}: translation item is not an object"], [], {}
    unit_id = actual.get("unit_id")
    if unit_id != uid:
        errors.append(f"{uid}: wrong unit_id {unit_id!r}")
    translation = actual.get("translation")
    if not isinstance(translation, str):
        errors.append(f"{uid}: translation is not a string")
        return errors, warnings, {}
    if not translation.strip():
        errors.append(f"{uid}: empty translation")
        return errors, warnings, {}

    source = expected["source_text"]
    src_pre, src_body = split_prefix(source)
    tr_pre, tr_body = split_prefix(translation)
    if src_pre and not translation.startswith(src_pre):
        errors.append(f"{uid}: leading control prefix {src_pre!r} was not preserved")

    # When a valid control prefix exists, both bodies exclude it.  The
    # translation always removes the required prefix so brackets can be
    # compared without counting malformed legacy [00 control markers.
    if src_pre:
        tr_body = tr_body if tr_pre == src_pre else translation[len(src_pre) :]
    else:
        tr_body = translation

    if src_body.count("[") != tr_body.count("["):
        errors.append(f"{uid}: opening bracket count changed")
    if src_body.count("]") != tr_body.count("]"):
        errors.append(f"{uid}: closing bracket count changed")
    if tag_codes(src_body) != tag_codes(tr_body):
        errors.append(
            f"{uid}: tag-code counts changed {dict(tag_codes(src_body))} -> {dict(tag_codes(tr_body))}"
        )
    if collections.Counter(FMT_RE.findall(src_body)) != collections.Counter(
        FMT_RE.findall(tr_body)
    ):
        errors.append(
            f"{uid}: format placeholders changed {FMT_RE.findall(src_body)} -> {FMT_RE.findall(tr_body)}"
        )
    if normalize_newlines(source).count("\n") != normalize_newlines(translation).count("\n"):
        errors.append(
            f"{uid}: newline count changed "
            f"{normalize_newlines(source).count(chr(10))} -> {normalize_newlines(translation).count(chr(10))}"
        )
    if any(ord(c) < 32 and c not in "\r\n\t" for c in translation):
        errors.append(f"{uid}: contains control characters")

    if KANA_RE.search(translation):
        warnings.append(f"{uid}: still contains kana: {translation[:80]!r}")
    if CC.convert(translation) != translation:
        warnings.append(f"{uid}: Traditional-Chinese characters detectable: {translation[:80]!r}")
    if translation.strip() == source.strip():
        warnings.append(f"{uid}: translation is identical to source")
    return errors, warnings, {
        "unit_id": uid,
        "category": expected.get("category"),
        "source": source,
        "translation": translation,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batches", nargs="+", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()

    if args.all:
        numbers = sorted(
            int(p.stem.split("_")[-1])
            for p in JOBS.glob("batch_*.json")
            if p.stem.split("_")[-1].isdigit()
        )
    elif args.batches:
        numbers = []
        for item in args.batches:
            item = str(item).replace("batch_", "").replace(".json", "")
            numbers.append(int(item))
    else:
        ap.error("specify --batches or --all")
    numbers = sorted(set(numbers))

    total_errors = 0
    total_warnings = 0
    total_units = 0
    report = {
        "batches": [],
        "errors": 0,
        "warnings": 0,
        "units": 0,
        "strict": args.strict,
    }
    for number in numbers:
        _, expected = read_batch(number)
        actual, read_error = read_output(number)
        batch_report = {
            "batch": f"batch_{number:02d}.json",
            "expected_units": len(expected),
            "errors": [],
            "warnings": [],
        }
        if read_error:
            batch_report["errors"].append(read_error)
            print(f"batch_{number:02d}: {read_error}")
            report["batches"].append(batch_report)
            total_errors += 1
            continue
        if not isinstance(actual, list):
            msg = "translations is not a list"
            batch_report["errors"].append(msg)
            print(f"batch_{number:02d}: {msg}")
            report["batches"].append(batch_report)
            total_errors += 1
            continue
        expected_ids = [u["unit_id"] for u in expected]
        actual_ids = [u.get("unit_id") if isinstance(u, dict) else None for u in actual]
        if actual_ids != expected_ids:
            missing = sorted(set(expected_ids) - set(actual_ids))
            extra = sorted(set(actual_ids) - set(expected_ids))
            batch_report["errors"].append(
                f"unit list/order differs; missing={missing[:20]} extra={extra[:20]}"
            )
        for exp, act in zip(expected, actual):
            errors, warnings, _ = validate_unit(exp, act)
            for err in errors:
                batch_report["errors"].append(err)
            for warn in warnings:
                batch_report["warnings"].append(warn)
        nerr = len(batch_report["errors"])
        nwarn = len(batch_report["warnings"])
        batch_report["translated_units"] = len(actual)
        total_units += len(actual)
        total_errors += nerr
        total_warnings += nwarn
        print(
            f"batch_{number:02d}: units {len(actual)}/{len(expected)}  errors {nerr}  warnings {nwarn}"
        )
        for err in batch_report["errors"][:25]:
            print("  ERROR", err)
        if nerr > 25:
            print(f"  ... {nerr - 25} more errors")
        for warn in batch_report["warnings"][:10]:
            print("  WARN ", warn)
        if nwarn > 10:
            print(f"  ... {nwarn - 10} more warnings")
        report["batches"].append(batch_report)

    report["errors"] = total_errors
    report["warnings"] = total_warnings
    report["units"] = total_units
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        json.dumps(
            {
                "batches": len(numbers),
                "units": total_units,
                "errors": total_errors,
                "warnings": total_warnings,
                "strict": args.strict,
            },
            ensure_ascii=False,
        )
    )
    return 1 if total_errors or (args.strict and total_warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
