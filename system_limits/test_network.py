"""
Network Limits Testing
Tests network boundaries: max connections, DNS resolution, bandwidth estimation.
"""

import socket
import time
import os
import urllib.request


def get_network_info():
    """Get basic network configuration."""
    info = {}
    info["hostname"] = socket.gethostname()
    try:
        info["fqdn"] = socket.getfqdn()
    except Exception:
        pass
    try:
        info["local_ip"] = socket.gethostbyname(socket.gethostname())
    except Exception:
        info["local_ip"] = "unknown"
    return info


def test_max_sockets():
    """Test how many sockets we can open."""
    print("\n--- Max Sockets Test ---")
    sockets = []
    count = 0

    try:
        while count < 10_000:  # Safety cap
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setblocking(False)
            sockets.append(s)
            count += 1
    except OSError as e:
        print(f"  OSError at {count} sockets: {e}")

    print(f"  Max sockets opened: {count}")

    for s in sockets:
        try:
            s.close()
        except Exception:
            pass

    return count


def test_dns_resolution():
    """Test DNS resolution speed."""
    print("\n--- DNS Resolution Test ---")
    domains = [
        "google.com",
        "github.com",
        "cloudflare.com",
        "amazon.com",
        "microsoft.com",
        "python.org",
        "stackoverflow.com",
        "wikipedia.org",
    ]

    results = {}
    for domain in domains:
        start = time.perf_counter()
        try:
            ip = socket.gethostbyname(domain)
            elapsed = (time.perf_counter() - start) * 1000
            results[domain] = {"ip": ip, "ms": elapsed}
            print(f"  {domain} -> {ip} ({elapsed:.1f}ms)")
        except socket.gaierror as e:
            elapsed = (time.perf_counter() - start) * 1000
            results[domain] = {"error": str(e), "ms": elapsed}
            print(f"  {domain} -> FAILED: {e} ({elapsed:.1f}ms)")

    return results


def test_port_range():
    """Test what port range we can bind to."""
    print("\n--- Port Binding Test ---")
    # Test ephemeral port allocation
    ports_bound = 0
    sockets = []

    try:
        for _ in range(500):  # Try to bind 500 random ports
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", 0))  # OS assigns port
            port = s.getsockname()[1]
            sockets.append((s, port))
            ports_bound += 1
    except OSError as e:
        print(f"  OSError after {ports_bound} binds: {e}")

    if sockets:
        ports = [p for _, p in sockets]
        print(f"  Bound {ports_bound} ports, range: {min(ports)}-{max(ports)}")
    else:
        print(f"  Could not bind any ports")

    # Test binding to low ports (usually requires root)
    low_port_ok = False
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", 8080))
        low_port_ok = True
        s.close()
        print(f"  Can bind to port 8080: Yes")
    except OSError:
        print(f"  Can bind to port 8080: No")

    for s, _ in sockets:
        s.close()

    return {"ports_bound": ports_bound, "low_port_access": low_port_ok}


def test_http_download():
    """Test HTTP download capability and estimate bandwidth."""
    print("\n--- HTTP Download Test ---")
    test_urls = [
        ("https://httpbin.org/bytes/1024", 1024),
        ("https://httpbin.org/bytes/102400", 102400),
    ]

    results = {}
    for url, expected_size in test_urls:
        start = time.perf_counter()
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as response:
                data = response.read()
            elapsed = time.perf_counter() - start
            size = len(data)
            speed = size / elapsed / 1024 if elapsed > 0 else 0
            results[url] = {"size": size, "time_ms": elapsed * 1000, "speed_kbps": speed}
            print(f"  {url}")
            print(f"    Downloaded {size} bytes in {elapsed*1000:.0f}ms ({speed:.1f} KB/s)")
        except Exception as e:
            results[url] = {"error": str(e)}
            print(f"  {url} -> FAILED: {e}")

    return results


def test_socket_buffer_sizes():
    """Test socket buffer size limits."""
    print("\n--- Socket Buffer Size Test ---")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # Get defaults
    default_send = s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)
    default_recv = s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
    print(f"  Default send buffer: {default_send:,} bytes")
    print(f"  Default recv buffer: {default_recv:,} bytes")

    # Try to increase
    max_send = default_send
    for size in [64*1024, 256*1024, 1024*1024, 4*1024*1024, 16*1024*1024]:
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, size)
            actual = s.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF)
            max_send = actual
        except OSError:
            break

    max_recv = default_recv
    for size in [64*1024, 256*1024, 1024*1024, 4*1024*1024, 16*1024*1024]:
        try:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, size)
            actual = s.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF)
            max_recv = actual
        except OSError:
            break

    print(f"  Max send buffer: {max_send:,} bytes")
    print(f"  Max recv buffer: {max_recv:,} bytes")
    s.close()

    return {"default_send": default_send, "default_recv": default_recv,
            "max_send": max_send, "max_recv": max_recv}


def run_all():
    """Run all network tests."""
    print("=" * 60)
    print("NETWORK LIMITS TEST")
    print("=" * 60)

    net_info = get_network_info()
    print("\nNetwork Info:")
    for key, val in net_info.items():
        print(f"  {key}: {val}")

    results = {}
    results["max_sockets"] = test_max_sockets()
    results["dns"] = test_dns_resolution()
    results["ports"] = test_port_range()
    results["buffers"] = test_socket_buffer_sizes()
    results["http"] = test_http_download()

    print("\n" + "=" * 60)
    print("NETWORK TEST SUMMARY")
    print("=" * 60)
    print(f"  Max sockets:        {results['max_sockets']}")
    print(f"  DNS domains tested: {len(results['dns'])}")
    print(f"  Ports bound:        {results['ports']['ports_bound']}")
    print(f"  Max send buffer:    {results['buffers']['max_send']:,} bytes")
    print(f"  Max recv buffer:    {results['buffers']['max_recv']:,} bytes")

    return results


if __name__ == "__main__":
    run_all()
