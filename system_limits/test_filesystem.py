"""
Filesystem Limits Testing
Tests file system boundaries: max files, file sizes, path lengths, I/O speed.
"""

import os
import time
import tempfile
import shutil


def get_disk_info(path="/"):
    """Get disk usage info."""
    usage = shutil.disk_usage(path)
    return {
        "total": usage.total,
        "used": usage.used,
        "free": usage.free,
    }


def format_bytes(n):
    """Format bytes into human-readable string."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def test_max_open_files():
    """Test how many files we can open simultaneously."""
    print("\n--- Max Open Files Test ---")
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    print(f"  ulimit soft: {soft}, hard: {hard}")

    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    handles = []
    count = 0

    try:
        while count < min(soft, 10_000):  # Cap at 10k for safety
            path = os.path.join(tmpdir, f"file_{count}.tmp")
            fh = open(path, "w")
            handles.append(fh)
            count += 1
    except OSError as e:
        print(f"  OSError at {count} files: {e}")

    print(f"  Successfully opened: {count} files simultaneously")

    for fh in handles:
        fh.close()
    shutil.rmtree(tmpdir, ignore_errors=True)
    return {"soft_limit": soft, "hard_limit": hard, "actual": count}


def test_max_files_in_dir():
    """Test how many files we can create in a single directory."""
    print("\n--- Max Files in Directory Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    count = 0
    target = 50_000  # Safety cap

    try:
        start = time.perf_counter()
        while count < target:
            path = os.path.join(tmpdir, f"f{count}")
            with open(path, "w") as f:
                f.write("x")
            count += 1
            if count % 10_000 == 0:
                elapsed = time.perf_counter() - start
                print(f"  Created {count:,} files in {elapsed:.1f}s")
    except OSError as e:
        print(f"  OSError at {count:,} files: {e}")

    elapsed = time.perf_counter() - start
    rate = count / elapsed if elapsed > 0 else 0
    print(f"  Total: {count:,} files in {elapsed:.1f}s ({rate:,.0f} files/sec)")

    shutil.rmtree(tmpdir, ignore_errors=True)
    return {"count": count, "rate": rate}


def test_path_length():
    """Test maximum path length."""
    print("\n--- Path Length Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    max_path = 0

    try:
        current = tmpdir
        depth = 0
        dirname = "a" * 200  # Long directory names

        while depth < 100:
            current = os.path.join(current, dirname)
            try:
                os.makedirs(current, exist_ok=True)
                max_path = len(current)
                depth += 1
            except OSError as e:
                print(f"  OSError at depth {depth}, path length {len(current)}: {e}")
                break
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    print(f"  Max path length achieved: {max_path} chars (depth: {depth})")
    return {"max_path_length": max_path, "depth": depth}


def test_filename_length():
    """Test maximum filename length."""
    print("\n--- Filename Length Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    max_len = 0

    try:
        for length in range(1, 1024):
            name = "x" * length
            path = os.path.join(tmpdir, name)
            try:
                with open(path, "w") as f:
                    f.write("test")
                max_len = length
                os.remove(path)
            except OSError:
                break
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    print(f"  Max filename length: {max_len} chars")
    return max_len


def test_write_speed():
    """Benchmark sequential write speed."""
    print("\n--- Write Speed Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    filepath = os.path.join(tmpdir, "benchmark.bin")
    chunk = b"\x00" * (1024 * 1024)  # 1MB
    total_mb = 256  # Write 256MB

    try:
        start = time.perf_counter()
        with open(filepath, "wb") as f:
            for i in range(total_mb):
                f.write(chunk)
            f.flush()
            os.fsync(f.fileno())
        elapsed = time.perf_counter() - start
        speed = total_mb / elapsed
        print(f"  Write: {total_mb} MB in {elapsed:.2f}s = {speed:.1f} MB/s")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    return speed


def test_read_speed():
    """Benchmark sequential read speed."""
    print("\n--- Read Speed Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    filepath = os.path.join(tmpdir, "benchmark.bin")
    chunk = b"\x00" * (1024 * 1024)
    total_mb = 256

    try:
        # Write first
        with open(filepath, "wb") as f:
            for _ in range(total_mb):
                f.write(chunk)

        # Clear page cache if possible (needs root, may fail)
        try:
            os.system("sync")
        except Exception:
            pass

        # Read benchmark
        start = time.perf_counter()
        with open(filepath, "rb") as f:
            while f.read(1024 * 1024):
                pass
        elapsed = time.perf_counter() - start
        speed = total_mb / elapsed
        print(f"  Read: {total_mb} MB in {elapsed:.2f}s = {speed:.1f} MB/s")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    return speed


def test_directory_depth():
    """Test maximum directory nesting depth."""
    print("\n--- Directory Depth Test ---")
    tmpdir = tempfile.mkdtemp(prefix="syslimit_")
    current = tmpdir
    depth = 0
    deepest = tmpdir

    try:
        while depth < 1000:
            current = os.path.join(current, "d")
            try:
                os.mkdir(current)
                deepest = current
                depth += 1
            except OSError as e:
                print(f"  OSError at depth {depth}: {e}")
                break
    finally:
        # Remove iteratively from deepest to avoid recursion limit
        cur = deepest
        while cur != tmpdir:
            try:
                os.rmdir(cur)
            except OSError:
                break
            cur = os.path.dirname(cur)
        shutil.rmtree(tmpdir, ignore_errors=True)

    print(f"  Max directory depth: {depth}")
    return depth


def run_all():
    """Run all filesystem tests."""
    print("=" * 60)
    print("FILESYSTEM LIMITS TEST")
    print("=" * 60)

    disk = get_disk_info("/")
    print("\nDisk Info (/):")
    for key, val in disk.items():
        print(f"  {key}: {format_bytes(val)}")

    results = {}
    results["open_files"] = test_max_open_files()
    results["filename_length"] = test_filename_length()
    results["path_length"] = test_path_length()
    results["dir_depth"] = test_directory_depth()
    results["files_in_dir"] = test_max_files_in_dir()
    results["write_speed"] = test_write_speed()
    results["read_speed"] = test_read_speed()

    print("\n" + "=" * 60)
    print("FILESYSTEM TEST SUMMARY")
    print("=" * 60)
    print(f"  Max open files:       {results['open_files']['actual']}")
    print(f"  Max filename length:  {results['filename_length']} chars")
    print(f"  Max path length:      {results['path_length']['max_path_length']} chars")
    print(f"  Max dir depth:        {results['dir_depth']}")
    print(f"  Files in dir (50k):   {results['files_in_dir']['count']:,} @ {results['files_in_dir']['rate']:,.0f}/sec")
    print(f"  Write speed:          {results['write_speed']:.1f} MB/s")
    print(f"  Read speed:           {results['read_speed']:.1f} MB/s")

    return results


if __name__ == "__main__":
    run_all()
