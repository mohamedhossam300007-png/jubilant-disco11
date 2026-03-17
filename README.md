# System Limits Testing Toolkit

A Python toolkit that probes and reports system resource boundaries. Useful for understanding what your environment can handle before deploying workloads.

## What it tests

| Module | What it measures |
|--------|-----------------|
| **Memory** | List/dict/bytearray allocation limits, string building capacity |
| **CPU** | Integer & float ops/sec, big number computation, recursion depth, multiprocessing speedup |
| **Filesystem** | Max open files, filename/path length, directory depth, read/write speed, file creation rate |
| **Network** | Max sockets, DNS resolution speed, port binding, socket buffer sizes, HTTP download |
| **Process** | ulimits, max threads, max subprocesses, environment size, PID limits |

## Usage

```bash
# Run all tests
python run_all_tests.py

# Run specific test modules
python run_all_tests.py memory
python run_all_tests.py cpu
python run_all_tests.py filesystem
python run_all_tests.py network
python run_all_tests.py process

# Run individual modules directly
python -m system_limits.test_memory
python -m system_limits.test_cpu
```

## Safety

All tests include safety caps to prevent the system from becoming unresponsive:
- Memory tests cap at 2GB allocation
- File creation caps at 50,000 files
- Thread creation caps at 5,000 threads
- Subprocess creation caps at 200 processes
- Socket creation caps at 10,000 sockets

## Requirements

- Python 3.7+
- Linux (uses `/proc` filesystem for some metrics)
- No external dependencies required
