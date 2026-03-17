"""
Process & OS Limits Testing
Tests process-related system boundaries: max processes, threads, ulimits, environment.
"""

import os
import sys
import resource
import threading
import time
import subprocess


def get_ulimits():
    """Get all resource limits."""
    print("\n--- Resource Limits (ulimits) ---")
    limits = {
        "RLIMIT_AS": ("Virtual memory", resource.RLIMIT_AS),
        "RLIMIT_CORE": ("Core file size", resource.RLIMIT_CORE),
        "RLIMIT_CPU": ("CPU time", resource.RLIMIT_CPU),
        "RLIMIT_DATA": ("Data segment", resource.RLIMIT_DATA),
        "RLIMIT_FSIZE": ("File size", resource.RLIMIT_FSIZE),
        "RLIMIT_NOFILE": ("Open files", resource.RLIMIT_NOFILE),
        "RLIMIT_NPROC": ("Max processes", resource.RLIMIT_NPROC),
        "RLIMIT_STACK": ("Stack size", resource.RLIMIT_STACK),
    }

    results = {}
    for name, (desc, res) in limits.items():
        soft, hard = resource.getrlimit(res)
        soft_str = "unlimited" if soft == resource.RLIM_INFINITY else str(soft)
        hard_str = "unlimited" if hard == resource.RLIM_INFINITY else str(hard)
        results[name] = {"soft": soft, "hard": hard, "description": desc}
        print(f"  {desc:20s} ({name}): soft={soft_str}, hard={hard_str}")

    return results


def get_system_info():
    """Get general system info."""
    print("\n--- System Info ---")
    info = {}
    info["platform"] = sys.platform
    info["python_version"] = sys.version
    info["pid"] = os.getpid()
    info["uid"] = os.getuid()
    info["gid"] = os.getgid()
    info["cwd"] = os.getcwd()

    try:
        with open("/proc/version", "r") as f:
            info["kernel"] = f.read().strip()
    except FileNotFoundError:
        pass

    for key, val in info.items():
        val_str = str(val)[:80]
        print(f"  {key}: {val_str}")

    return info


def test_max_threads():
    """Test how many threads we can create."""
    print("\n--- Max Threads Test ---")
    threads = []
    count = 0
    barrier = threading.Event()

    def sleeper():
        barrier.wait()

    try:
        while count < 5000:  # Safety cap
            t = threading.Thread(target=sleeper, daemon=True)
            t.start()
            threads.append(t)
            count += 1
            if count % 500 == 0:
                print(f"  Created {count} threads...")
    except (RuntimeError, OSError) as e:
        print(f"  Error at {count} threads: {e}")

    print(f"  Max threads created: {count}")

    # Clean up
    barrier.set()
    for t in threads:
        t.join(timeout=1)

    return count


def test_max_subprocesses():
    """Test how many subprocesses we can spawn."""
    print("\n--- Max Subprocesses Test ---")
    procs = []
    count = 0

    try:
        while count < 200:  # Safety cap
            p = subprocess.Popen(
                ["sleep", "10"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            procs.append(p)
            count += 1
            if count % 50 == 0:
                print(f"  Spawned {count} subprocesses...")
    except OSError as e:
        print(f"  OSError at {count} subprocesses: {e}")

    print(f"  Max subprocesses: {count}")

    for p in procs:
        try:
            p.kill()
            p.wait(timeout=2)
        except Exception:
            pass

    return count


def test_environment_size():
    """Test how large the environment can be."""
    print("\n--- Environment Size Test ---")

    # Current env size
    current_size = sum(len(k) + len(v) for k, v in os.environ.items())
    print(f"  Current env size: {current_size:,} bytes ({len(os.environ)} vars)")

    # Test adding large env vars
    max_size = 0
    test_env = dict(os.environ)
    try:
        for i in range(1000):
            key = f"SYSLIMIT_TEST_{i}"
            val = "x" * 10_000  # 10KB per var
            test_env[key] = val
            # Test if we can spawn a process with this env
            result = subprocess.run(
                ["true"],
                env=test_env,
                capture_output=True,
                timeout=5,
            )
            if result.returncode != 0:
                break
            max_size = sum(len(k) + len(v) for k, v in test_env.items())
            if i % 20 == 0 and i > 0:
                print(f"  Env size: {max_size:,} bytes ({len(test_env)} vars)")
            if max_size > 2_000_000:  # Safety cap at 2MB
                print(f"  Reached safety cap at {max_size:,} bytes")
                break
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"  Error at {max_size:,} bytes: {e}")

    print(f"  Max env size tested: {max_size:,} bytes")
    return {"current_bytes": current_size, "max_bytes": max_size}


def test_pid_info():
    """Check PID-related limits."""
    print("\n--- PID Info ---")
    pid = os.getpid()
    ppid = os.getppid()
    print(f"  Current PID: {pid}")
    print(f"  Parent PID:  {ppid}")

    try:
        with open("/proc/sys/kernel/pid_max", "r") as f:
            pid_max = int(f.read().strip())
        print(f"  PID max:     {pid_max}")
    except FileNotFoundError:
        pid_max = None
        print(f"  PID max:     unknown")

    try:
        with open("/proc/sys/kernel/threads-max", "r") as f:
            threads_max = int(f.read().strip())
        print(f"  Threads max: {threads_max}")
    except FileNotFoundError:
        threads_max = None

    return {"pid": pid, "ppid": ppid, "pid_max": pid_max, "threads_max": threads_max}


def run_all():
    """Run all process tests."""
    print("=" * 60)
    print("PROCESS & OS LIMITS TEST")
    print("=" * 60)

    results = {}
    results["system_info"] = get_system_info()
    results["ulimits"] = get_ulimits()
    results["pid_info"] = test_pid_info()
    results["max_threads"] = test_max_threads()
    results["max_subprocesses"] = test_max_subprocesses()
    results["env_size"] = test_environment_size()

    print("\n" + "=" * 60)
    print("PROCESS TEST SUMMARY")
    print("=" * 60)
    print(f"  Max threads:        {results['max_threads']}")
    print(f"  Max subprocesses:   {results['max_subprocesses']}")
    print(f"  Max env size:       {results['env_size']['max_bytes']:,} bytes")
    if results['pid_info']['pid_max']:
        print(f"  PID max:            {results['pid_info']['pid_max']}")

    return results


if __name__ == "__main__":
    run_all()
