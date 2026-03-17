"""
CPU Limits Testing
Tests CPU performance boundaries: single-core speed, multi-core, and computation limits.
"""

import time
import os
import multiprocessing


def get_cpu_info():
    """Get CPU information from the system."""
    info = {}
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.startswith("model name"):
                    info["model"] = line.split(":")[1].strip()
                elif line.startswith("cpu MHz"):
                    info["mhz"] = line.split(":")[1].strip()
                elif line.startswith("processor"):
                    info["processors"] = int(line.split(":")[1].strip()) + 1
    except FileNotFoundError:
        pass

    info["cpu_count_logical"] = os.cpu_count() or 1
    info["cpu_count_mp"] = multiprocessing.cpu_count()
    return info


def benchmark_integer_ops(duration_sec=3):
    """Benchmark integer arithmetic operations per second."""
    print(f"\n--- Integer Ops Benchmark ({duration_sec}s) ---")
    count = 0
    start = time.perf_counter()
    deadline = start + duration_sec

    while time.perf_counter() < deadline:
        # Do a batch of integer operations
        x = 0
        for _ in range(10_000):
            x += 1
            x *= 3
            x //= 2
            x ^= 0xFF
        count += 10_000

    elapsed = time.perf_counter() - start
    ops_per_sec = count / elapsed
    print(f"  Integer ops: {ops_per_sec:,.0f} ops/sec")
    return ops_per_sec


def benchmark_float_ops(duration_sec=3):
    """Benchmark floating-point operations per second."""
    import math
    print(f"\n--- Float Ops Benchmark ({duration_sec}s) ---")
    count = 0
    start = time.perf_counter()
    deadline = start + duration_sec

    while time.perf_counter() < deadline:
        x = 1.0
        for _ in range(10_000):
            x = math.sin(x) + math.cos(x)
            x = math.sqrt(abs(x) + 1.0)
            x = math.log(x + 1.0)
        count += 10_000

    elapsed = time.perf_counter() - start
    ops_per_sec = count / elapsed
    print(f"  Float ops: {ops_per_sec:,.0f} ops/sec")
    return ops_per_sec


def _worker_task(n):
    """CPU-intensive task for multiprocessing test."""
    total = 0
    for i in range(n):
        total += i * i
    return total


def benchmark_multiprocessing():
    """Test how many CPU cores we can effectively use."""
    print("\n--- Multiprocessing Benchmark ---")
    num_cpus = os.cpu_count() or 1
    work_size = 2_000_000
    tasks = [work_size] * num_cpus * 2

    # Single process baseline
    start = time.perf_counter()
    for t in tasks:
        _worker_task(t)
    single_time = time.perf_counter() - start
    print(f"  Single process ({len(tasks)} tasks): {single_time:.2f}s")

    # Multi process
    start = time.perf_counter()
    with multiprocessing.Pool(processes=num_cpus) as pool:
        pool.map(_worker_task, tasks)
    multi_time = time.perf_counter() - start
    print(f"  Multi process ({num_cpus} workers, {len(tasks)} tasks): {multi_time:.2f}s")

    speedup = single_time / multi_time if multi_time > 0 else 0
    print(f"  Speedup: {speedup:.2f}x")
    return {"single_time": single_time, "multi_time": multi_time, "speedup": speedup, "workers": num_cpus}


def benchmark_big_numbers(duration_sec=3):
    """Test large number computation speed."""
    print(f"\n--- Big Number Benchmark ({duration_sec}s) ---")

    # Fibonacci with big numbers
    start = time.perf_counter()
    a, b = 0, 1
    count = 0
    while time.perf_counter() - start < duration_sec:
        a, b = b, a + b
        count += 1
        if count >= 500_000:
            break

    elapsed = time.perf_counter() - start
    # Estimate digits without converting to string (avoids int-to-str limit in Python 3.11+)
    import math
    try:
        digits = int(math.log10(a)) + 1 if a > 0 else 0
    except (ValueError, OverflowError):
        digits = -1  # too large to estimate
    print(f"  Fibonacci iterations: {count:,}")
    print(f"  Result has ~{digits:,} digits")
    print(f"  Time: {elapsed:.2f}s")
    return {"iterations": count, "digits": digits}


def test_recursion_depth():
    """Find the maximum recursion depth."""
    print("\n--- Recursion Depth Test ---")
    import sys
    current_limit = sys.getrecursionlimit()
    print(f"  Default recursion limit: {current_limit}")

    # Try to find actual stack depth
    def recurse(depth=0):
        try:
            return recurse(depth + 1)
        except RecursionError:
            return depth

    max_depth = recurse()
    print(f"  Actual max depth reached: {max_depth}")
    return {"limit": current_limit, "actual_max": max_depth}


def run_all():
    """Run all CPU tests and print summary."""
    print("=" * 60)
    print("CPU LIMITS TEST")
    print("=" * 60)

    cpu_info = get_cpu_info()
    print("\nCPU Info:")
    for key, val in cpu_info.items():
        print(f"  {key}: {val}")

    results = {}
    results["int_ops"] = benchmark_integer_ops(duration_sec=2)
    results["float_ops"] = benchmark_float_ops(duration_sec=2)
    results["big_numbers"] = benchmark_big_numbers(duration_sec=2)
    results["recursion"] = test_recursion_depth()
    results["multiprocessing"] = benchmark_multiprocessing()

    print("\n" + "=" * 60)
    print("CPU TEST SUMMARY")
    print("=" * 60)
    print(f"  Integer ops/sec:    {results['int_ops']:,.0f}")
    print(f"  Float ops/sec:      {results['float_ops']:,.0f}")
    print(f"  Big num fib iters:  {results['big_numbers']['iterations']:,}")
    print(f"  Max recursion:      {results['recursion']['actual_max']}")
    print(f"  MP speedup:         {results['multiprocessing']['speedup']:.2f}x ({results['multiprocessing']['workers']} cores)")

    return results


if __name__ == "__main__":
    run_all()
