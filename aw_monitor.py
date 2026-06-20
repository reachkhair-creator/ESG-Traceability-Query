"""
AW Performance Monitor
=======================
Logs Active Workspace page/module load times by hitting a set of URLs
and timing the response, then flags any module exceeding a defined
threshold — giving admins an early warning before users start reporting
slowdowns.

This uses simple HTTP timing against configured endpoints rather than
browser automation, so it's lightweight enough to run on a schedule
(cron / Task Scheduler) without extra dependencies like Selenium.

Usage:
    python aw_monitor.py config.json

Author: Syed Khair
"""

import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.error import URLError


@dataclass
class ModuleResult:
    name: str
    url: str
    load_time_ms: float
    status: str  # "OK", "SLOW", "ERROR"
    threshold_ms: float


def load_config(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def measure_load_time(name: str, url: str, threshold_ms: float, timeout: int = 10) -> ModuleResult:
    start = time.perf_counter()
    try:
        with urlopen(url, timeout=timeout) as response:
            response.read()
        elapsed_ms = (time.perf_counter() - start) * 1000
        status = "SLOW" if elapsed_ms > threshold_ms else "OK"
        return ModuleResult(name, url, round(elapsed_ms, 1), status, threshold_ms)
    except URLError as e:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return ModuleResult(name, url, round(elapsed_ms, 1), f"ERROR: {e.reason}", threshold_ms)


def run_checks(config: dict) -> list[ModuleResult]:
    results = []
    for module in config["modules"]:
        result = measure_load_time(
            name=module["name"],
            url=module["url"],
            threshold_ms=module.get("threshold_ms", 2000),
        )
        results.append(result)
    return results


def append_log(results: list[ModuleResult], log_path: str = "aw_performance_log.csv") -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    is_new_file = False
    try:
        open(log_path, "r", encoding="utf-8").close()
    except FileNotFoundError:
        is_new_file = True

    with open(log_path, "a", encoding="utf-8") as f:
        if is_new_file:
            f.write("timestamp,module,load_time_ms,status,threshold_ms\n")
        for r in results:
            f.write(f"{timestamp},{r.name},{r.load_time_ms},{r.status},{r.threshold_ms}\n")


def print_report(results: list[ModuleResult]) -> None:
    flagged = [r for r in results if r.status != "OK"]

    print(f"Checked {len(results)} module(s).\n")
    for r in results:
        marker = "⚠️ " if r.status != "OK" else "✅ "
        print(f"{marker}{r.name}: {r.load_time_ms}ms (threshold {r.threshold_ms}ms) — {r.status}")

    if flagged:
        print(f"\n{len(flagged)} module(s) need attention.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python aw_monitor.py <config.json>")
        sys.exit(1)

    cfg = load_config(sys.argv[1])
    check_results = run_checks(cfg)
    print_report(check_results)
    append_log(check_results)
