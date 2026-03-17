#!/usr/bin/env python3
"""
System Limits Testing - Main Runner
Runs all system limit tests and produces a comprehensive report.

Usage:
    python run_all_tests.py              # Run all tests
    python run_all_tests.py memory       # Run only memory tests
    python run_all_tests.py cpu          # Run only CPU tests
    python run_all_tests.py filesystem   # Run only filesystem tests
    python run_all_tests.py network      # Run only network tests
    python run_all_tests.py process      # Run only process tests
"""

import sys
import time
import json
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from system_limits import test_memory
from system_limits import test_cpu
from system_limits import test_filesystem
from system_limits import test_network
from system_limits import test_process


AVAILABLE_TESTS = {
    "memory": ("Memory Limits", test_memory.run_all),
    "cpu": ("CPU Limits", test_cpu.run_all),
    "filesystem": ("Filesystem Limits", test_filesystem.run_all),
    "network": ("Network Limits", test_network.run_all),
    "process": ("Process & OS Limits", test_process.run_all),
}


def main():
    selected = sys.argv[1:] if len(sys.argv) > 1 else list(AVAILABLE_TESTS.keys())

    # Validate selections
    for name in selected:
        if name not in AVAILABLE_TESTS:
            print(f"Unknown test: {name}")
            print(f"Available: {', '.join(AVAILABLE_TESTS.keys())}")
            sys.exit(1)

    print("#" * 70)
    print("#  SYSTEM LIMITS TESTING TOOLKIT")
    print(f"#  Running: {', '.join(selected)}")
    print(f"#  Time: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}")
    print("#" * 70)

    all_results = {}
    total_start = time.perf_counter()

    for name in selected:
        desc, runner = AVAILABLE_TESTS[name]
        print(f"\n\n{'#' * 70}")
        print(f"# Starting: {desc}")
        print(f"{'#' * 70}")

        start = time.perf_counter()
        try:
            results = runner()
            elapsed = time.perf_counter() - start
            all_results[name] = {"status": "ok", "time_sec": elapsed}
            print(f"\n  [{desc}] completed in {elapsed:.1f}s")
        except Exception as e:
            elapsed = time.perf_counter() - start
            all_results[name] = {"status": "error", "error": str(e), "time_sec": elapsed}
            print(f"\n  [{desc}] FAILED after {elapsed:.1f}s: {e}")

    total_elapsed = time.perf_counter() - total_start

    print(f"\n\n{'#' * 70}")
    print(f"# ALL TESTS COMPLETE - Total time: {total_elapsed:.1f}s")
    print(f"{'#' * 70}")

    for name, result in all_results.items():
        status = "OK" if result["status"] == "ok" else "FAIL"
        print(f"  [{status}] {AVAILABLE_TESTS[name][0]:25s} ({result['time_sec']:.1f}s)")

    return all_results


if __name__ == "__main__":
    main()
