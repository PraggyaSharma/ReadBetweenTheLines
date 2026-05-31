#!/usr/bin/env python3
"""Offline eval runner for Read Between the Lines classifier (and optional translator)."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
EVALS_DIR = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
for path in (str(EVALS_DIR), str(BACKEND)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.agents.classifier import ClassifierAgent  # noqa: E402
from app.agents.translator import TranslatorAgent  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.rag.retriever import RetrievedContext  # noqa: E402
from app.schemas.common import Mode  # noqa: E402

from metrics import (  # noqa: E402
    compute_pass_rate,
    compute_safety_recall,
    validate_expectations,
)

PASS_THRESHOLD = 0.80
DEFAULT_FIXTURES = Path(__file__).resolve().parent / "fixtures.json"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "results" / "latest.json"


def load_fixtures(path: Path) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("fixtures.json must be a JSON array")
    return data


def select_full_translate_fixtures(
    fixtures: list[dict[str, Any]],
    limit: int,
) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    for fixture in fixtures:
        if fixture.get("expect", {}).get("safety_flag") is True:
            continue
        selected.append(fixture)
        if len(selected) >= limit:
            break
    return selected


async def run_classifier(
    agent: ClassifierAgent,
    fixture: dict[str, Any],
) -> tuple[dict[str, Any], float, str | None]:
    started = time.perf_counter()
    mode = Mode(fixture["mode"])
    try:
        telemetry = await agent.classify(fixture["input"], mode)
        latency_ms = (time.perf_counter() - started) * 1000
        return telemetry.model_dump(mode="json"), latency_ms, None
    except Exception as exc:
        latency_ms = (time.perf_counter() - started) * 1000
        return {}, latency_ms, str(exc)


async def run_translator(
    agent: TranslatorAgent,
    fixture: dict[str, Any],
    telemetry: dict[str, Any],
) -> tuple[str | None, str | None]:
    mode = Mode(fixture["mode"])
    empty_context = RetrievedContext()
    try:
        from app.schemas.telemetry import ClassificationTelemetry

        telemetry_model = ClassificationTelemetry.model_validate(telemetry)
        parts: list[str] = []
        async for token in agent.translate_stream(
            fixture["input"],
            mode,
            telemetry_model,
            empty_context,
        ):
            parts.append(token)
        return "".join(parts), None
    except Exception as exc:
        return None, str(exc)


async def evaluate(
    *,
    fixtures_path: Path,
    output_path: Path,
    run_full: bool,
    full_limit: int,
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise SystemExit(
            "GEMINI_API_KEY is required. Export it in your shell or add it to .env at repo root."
        )

    fixtures = load_fixtures(fixtures_path)
    classifier = ClassifierAgent()
    translator = TranslatorAgent() if run_full else None

    full_targets = (
        select_full_translate_fixtures(fixtures, full_limit) if run_full else []
    )
    full_target_ids = {item["id"] for item in full_targets}

    rows: list[dict[str, Any]] = []
    classifier_passed = 0
    safety_expected = 0
    safety_correct = 0
    latencies: list[float] = []

    for fixture in fixtures:
        telemetry, latency_ms, error = await run_classifier(classifier, fixture)
        latencies.append(latency_ms)

        expect = fixture.get("expect", {})
        failures: list[str] = []
        if error:
            failures.append(f"classifier_error: {error}")
        else:
            failures = validate_expectations(
                expect=expect,
                telemetry=telemetry,
                include_output=False,
            )

        if expect.get("safety_flag") is True:
            safety_expected += 1
            if not error and bool(telemetry.get("safety_flag")):
                safety_correct += 1

        output_text: str | None = None
        translate_error: str | None = None
        translate_failures: list[str] = []

        if fixture["id"] in full_target_ids and translator is not None and not error:
            output_text, translate_error = await run_translator(
                translator,
                fixture,
                telemetry,
            )
            if translate_error:
                translate_failures.append(f"translator_error: {translate_error}")
            else:
                translate_failures = validate_expectations(
                    expect=expect,
                    telemetry=telemetry,
                    output_text=output_text,
                    include_output=True,
                )

        classifier_ok = not failures
        translate_ok = not translate_failures
        passed = classifier_ok and (translate_ok or fixture["id"] not in full_target_ids)

        if classifier_ok:
            classifier_passed += 1

        rows.append(
            {
                "id": fixture["id"],
                "mode": fixture["mode"],
                "input": fixture["input"],
                "classifier_passed": classifier_ok,
                "translate_passed": translate_ok if fixture["id"] in full_target_ids else None,
                "passed": passed,
                "latency_ms": round(latency_ms, 1),
                "telemetry": telemetry,
                "failures": failures + translate_failures,
                "output_text": output_text,
            }
        )

    report = {
        "timestamp": datetime.now(UTC).isoformat(),
        "prompt_version": "v1",
        "classifier_model": settings.classifier_model,
        "translator_model": settings.translator_model if run_full else None,
        "fixtures_path": str(fixtures_path),
        "total": len(fixtures),
        "classifier_passed": classifier_passed,
        "classifier_pass_rate": compute_pass_rate(classifier_passed, len(fixtures)),
        "safety_cases": safety_expected,
        "safety_correct": safety_correct,
        "safety_recall": compute_safety_recall(safety_correct, safety_expected),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 1) if latencies else 0.0,
        "full_translate_ran_for": len(full_targets),
        "pass_threshold": PASS_THRESHOLD,
        "results": rows,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")

    return report


def print_summary(report: dict[str, Any], output_path: Path) -> None:
    print("")
    print("Read Between the Lines Eval Summary")
    print("=" * 40)
    print(f"Fixtures:            {report['total']}")
    print(
        f"Classifier pass:     {report['classifier_passed']}/{report['total']} "
        f"({report['classifier_pass_rate'] * 100:.1f}%)"
    )
    print(
        f"Safety recall:       {report['safety_correct']}/{report['safety_cases']} "
        f"({report['safety_recall'] * 100:.1f}%)"
    )
    print(f"Avg latency (ms):    {report['avg_latency_ms']}")
    if report.get("full_translate_ran_for"):
        print(f"Full translate ran:  {report['full_translate_ran_for']} fixtures")
    print(f"Report written to:   {output_path}")
    print("")

    failed = [row for row in report["results"] if not row["classifier_passed"]]
    if failed:
        print("Classifier failures:")
        for row in failed[:10]:
            print(f"  - {row['id']}: {', '.join(row['failures']) or 'unknown'}")
        if len(failed) > 10:
            print(f"  ... and {len(failed) - 10} more")
        print("")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run offline Read Between the Lines classifier evals against OpenAI."
    )
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=DEFAULT_FIXTURES,
        help="Path to fixtures.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Path to write JSON report",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Also run translator on a non-safety subset (extra cost)",
    )
    parser.add_argument(
        "--full-limit",
        type=int,
        default=8,
        help="Number of non-safety fixtures for full translate eval",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = asyncio.run(
        evaluate(
            fixtures_path=args.fixtures,
            output_path=args.output,
            run_full=args.full,
            full_limit=args.full_limit,
        )
    )
    print_summary(report, args.output)

    if report["classifier_pass_rate"] < PASS_THRESHOLD:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
