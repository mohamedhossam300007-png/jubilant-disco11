"""
Memory Limits Testing
Tests how much memory the system can allocate before hitting limits.
"""

import sys
import os
import gc


def get_memory_info():
    """Get current memory usage from /proc/meminfo and process stats."""
    info = {}

    # System-wide memory
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                parts = line.split()
                if parts[0] in ("MemTotal:", "MemFree:", "MemAvailable:", "SwapTotal:", "SwapFree:"):
                    info[parts[0].rstrip(":")] = int(parts[1]) * 1024  # Convert KB to bytes
    except FileNotFoundError:
        pass

    # Process memory (RSS)
    try:
        with open(f"/proc/{os.getpid()}/status", "r") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    info["ProcessRSS"] = int(line.split()[1]) * 1024
                elif line.startswith("VmSize:"):
                    info["ProcessVirtual"] = int(line.split()[1]) * 1024
    except FileNotFoundError:
        pass

    return info


def format_bytes(n):
    """Format bytes into human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def test_list_allocation():
    """Test how many items we can add to a list."""
    print("\n--- List Allocation Test ---")
    items = []
    count = 0
    chunk = 100_000

    try:
        while True:
            items.extend(range(chunk))
            count += chunk
            if count % 1_000_000 == 0:
                mem = get_memory_info()
                rss = mem.get("ProcessRSS", 0)
                print(f"  List size: {count:,} items | Process RSS: {format_bytes(rss)}")
            if count >= 50_000_000:  # Safety cap at 50M items
                print(f"  Reached safety cap at {count:,} items")
                break
    except MemoryError:
        print(f"  MemoryError at {count:,} items")

    del items
    gc.collect()
    return count


def test_bytearray_allocation():
    """Test how large a bytearray we can allocate."""
    print("\n--- Bytearray Allocation Test ---")
    size_mb = 0
    chunk_mb = 64
    blocks = []

    try:
        while True:
            blocks.append(bytearray(chunk_mb * 1024 * 1024))
            size_mb += chunk_mb
            mem = get_memory_info()
            rss = mem.get("ProcessRSS", 0)
            print(f"  Allocated: {size_mb} MB | Process RSS: {format_bytes(rss)}")
            if size_mb >= 2048:  # Safety cap at 2GB
                print(f"  Reached safety cap at {size_mb} MB")
                break
    except MemoryError:
        print(f"  MemoryError at {size_mb} MB")

    del blocks
    gc.collect()
    return size_mb


def test_dict_allocation():
    """Test how many dict entries we can create."""
    print("\n--- Dict Allocation Test ---")
    d = {}
    count = 0
    chunk = 100_000

    try:
        while True:
            for i in range(count, count + chunk):
                d[i] = i
            count += chunk
            if count % 1_000_000 == 0:
                mem = get_memory_info()
                rss = mem.get("ProcessRSS", 0)
                print(f"  Dict size: {count:,} entries | Process RSS: {format_bytes(rss)}")
            if count >= 20_000_000:  # Safety cap
                print(f"  Reached safety cap at {count:,} entries")
                break
    except MemoryError:
        print(f"  MemoryError at {count:,} entries")

    del d
    gc.collect()
    return count


def test_string_concatenation():
    """Test how large a string we can build."""
    print("\n--- String Building Test ---")
    parts = []
    size_mb = 0
    chunk = "x" * (1024 * 1024)  # 1MB chunk

    try:
        while True:
            parts.append(chunk)
            size_mb += 1
            if size_mb % 64 == 0:
                mem = get_memory_info()
                rss = mem.get("ProcessRSS", 0)
                print(f"  String parts: {size_mb} MB | Process RSS: {format_bytes(rss)}")
            if size_mb >= 1024:  # Safety cap at 1GB
                print(f"  Reached safety cap at {size_mb} MB")
                break
    except MemoryError:
        print(f"  MemoryError at {size_mb} MB total")

    del parts
    gc.collect()
    return size_mb


def run_all():
    """Run all memory tests and print summary."""
    print("=" * 60)
    print("MEMORY LIMITS TEST")
    print("=" * 60)

    # Show initial system state
    mem = get_memory_info()
    print("\nSystem Memory Info:")
    for key, val in mem.items():
        print(f"  {key}: {format_bytes(val)}")

    print(f"\nPython max int size: unlimited (arbitrary precision)")
    print(f"sys.maxsize: {sys.maxsize:,}")

    results = {}
    results["list_items"] = test_list_allocation()
    results["bytearray_mb"] = test_bytearray_allocation()
    results["dict_entries"] = test_dict_allocation()
    results["string_mb"] = test_string_concatenation()

    print("\n" + "=" * 60)
    print("MEMORY TEST SUMMARY")
    print("=" * 60)
    print(f"  Max list items:      {results['list_items']:,}")
    print(f"  Max bytearray:       {results['bytearray_mb']} MB")
    print(f"  Max dict entries:    {results['dict_entries']:,}")
    print(f"  Max string parts:    {results['string_mb']} MB")

    return results


if __name__ == "__main__":
    run_all()
