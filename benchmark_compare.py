#!/usr/bin/env python3
"""
Benchmark comparing Argo Go (via gopy), pure Python Argo, JSON, and CBOR.
Uses the same 20-user payload as the Python benchmark.
"""

import json
import sys
import time
import os

# Import Go-based Argo
try:
    from argo import Encode as GoEncode, Decode as GoDecode
except ImportError:
    print("ERROR: Cannot import argo module (Go bindings).")
    print("Please run build.sh first to build and install the Go bindings.")
    sys.exit(1)

# Import Python Argo implementation
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../argo-python')))
try:
    from argo import ArgoSerializer
except ImportError:
    print("ERROR: Cannot import ArgoSerializer from ../argo-python")
    print("Please ensure the Python Argo implementation exists at ../argo-python/argo.py")
    sys.exit(1)

# Import CBOR
try:
    import cbor2
except ImportError:
    print("WARNING: cbor2 not installed. Installing...")
    os.system("pip install cbor2")
    import cbor2

def generate_payload():
    """Generate a realistic 20-user payload for benchmarking."""
    names = [
        "Alice Chen", "Bob Martinez", "Priya Patel", "James O'Brien", "Yuki Tanaka",
        "Sofia Rodriguez", "Ahmed Hassan", "Emma Wilson", "Carlos Silva", "Mei Lin",
        "David Kim", "Anna Kowalski", "Omar Farouk", "Sarah Johnson", "Raj Gupta",
        "Laura Schmidt", "John Okafor", "Maria Costa", "Wei Zhang", "Fatima Ali"
    ]
    cities = ["New York", "London", "Tokyo", "Paris", "Berlin", "São Paulo", "Mumbai", "Sydney", "Toronto", "Seoul"]
    industries = ["Tech", "Finance", "Health", "Education", "Retail", "Energy", "Media", "Auto", "Aerospace", "Agri"]
    countries = ["US", "UK", "JP", "FR", "DE", "BR", "IN", "AU", "CA", "KR"]

    users = []
    for i in range(20):
        user = {
            "id": str(i + 1),
            "name": names[i],
            "email": f"{names[i].lower().replace(' ', '.').replace(chr(39), '')}@example.com",
            "age": 25 + (i * 2) % 40,
            "score": 75.5 + i * 1.3,
            "active": i % 3 != 0,
            "tags": [f"tag{j}" for j in range(5)],
            "address": {
                "street": f"{100 + i * 7} Main St",
                "city": cities[i % 10],
                "state": f"State{i}",
                "zip_code": f"{10000 + i * 111}",
                "country": countries[i % 10]
            },
            "company": {
                "name": f"Corp {i+1}",
                "industry": industries[i % 10],
                "employee_count": 100 + i * 50,
                "founded_year": 1990 + i,
                "revenue": 1000000.0 + i * 50000.0
            },
            "friends": [str((i + j) % 20 + 1) for j in range(1, 4)]
        }
        users.append(user)

    return {"data": {"users": users}}

def benchmark_format(name, serialize_fn, deserialize_fn, data, iterations=1000):
    """Benchmark a serialization format."""
    print(f"\nBenchmarking {name}...")

    # Warm-up
    for _ in range(10):
        serialized = serialize_fn(data)
        _ = deserialize_fn(serialized)

    # Benchmark serialization
    start = time.perf_counter()
    for _ in range(iterations):
        serialized = serialize_fn(data)
    serialize_time = (time.perf_counter() - start) / iterations * 1_000_000  # Convert to microseconds

    # Get size
    serialized = serialize_fn(data)
    size = len(serialized)

    # Benchmark deserialization
    start = time.perf_counter()
    for _ in range(iterations):
        _ = deserialize_fn(serialized)
    deserialize_time = (time.perf_counter() - start) / iterations * 1_000_000  # Convert to microseconds

    return serialize_time, deserialize_time, size

def main():
    print("=" * 80)
    print("Argo Go vs Python Argo vs JSON vs CBOR Benchmark")
    print("=" * 80)

    payload = generate_payload()
    print(f"\nPayload: {len(payload['data']['users'])} users")
    print(f"JSON size: {len(json.dumps(payload).encode())} bytes")

    iterations = 1000
    print(f"Running {iterations} iterations per format...\n")

    results = {}

    # Benchmark JSON
    results['JSON'] = benchmark_format(
        'JSON',
        lambda d: json.dumps(d).encode(),
        lambda b: json.loads(b.decode()),
        payload,
        iterations
    )

    # Benchmark Python Argo
    python_argo = ArgoSerializer()
    results['Argo (Python)'] = benchmark_format(
        'Argo (Python)',
        lambda d: python_argo.serialize(d),
        lambda b: python_argo.deserialize(b),
        payload,
        iterations
    )

    # Benchmark Go Argo (via gopy)
    results['Argo (Go+gopy)'] = benchmark_format(
        'Argo (Go+gopy)',
        lambda d: bytes(GoEncode(json.dumps(d))),
        lambda b: json.loads(GoDecode(bytes(b))),
        payload,
        iterations
    )

    # Benchmark CBOR
    results['CBOR'] = benchmark_format(
        'CBOR',
        lambda d: cbor2.dumps(d),
        lambda b: cbor2.loads(b),
        payload,
        iterations
    )

    # Print results table
    print("\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)
    print(f"{'Format':<20} | {'Serialize (μs)':<15} | {'Deserialize (μs)':<17} | {'Size (bytes)':<12} | {'Size vs JSON':<12}")
    print("-" * 80)

    json_size = results['JSON'][2]
    for name in ['JSON', 'Argo (Python)', 'Argo (Go+gopy)', 'CBOR']:
        ser_time, deser_time, size = results[name]
        size_ratio = size / json_size
        print(f"{name:<20} | {ser_time:>14.2f} | {deser_time:>16.2f} | {size:>11} | {size_ratio:>11.2f}x")

    # Analysis
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)

    py_argo_ser, py_argo_deser, py_argo_size = results['Argo (Python)']
    go_argo_ser, go_argo_deser, go_argo_size = results['Argo (Go+gopy)']
    json_ser, json_deser, _ = results['JSON']

    print(f"\n1. Go vs Python Argo (Serialization):")
    if go_argo_ser < py_argo_ser:
        speedup = py_argo_ser / go_argo_ser
        print(f"   Go+gopy is {speedup:.2f}x FASTER than pure Python")
    else:
        slowdown = go_argo_ser / py_argo_ser
        print(f"   Go+gopy is {slowdown:.2f}x SLOWER than pure Python")
        print(f"   (Note: This includes JSON encoding overhead for gopy interface)")

    print(f"\n2. Go vs Python Argo (Deserialization):")
    if go_argo_deser < py_argo_deser:
        speedup = py_argo_deser / go_argo_deser
        print(f"   Go+gopy is {speedup:.2f}x FASTER than pure Python")
    else:
        slowdown = go_argo_deser / py_argo_deser
        print(f"   Go+gopy is {slowdown:.2f}x SLOWER than pure Python")
        print(f"   (Note: This includes JSON decoding overhead for gopy interface)")

    print(f"\n3. Argo vs JSON (Size):")
    json_to_argo_ratio = json_size / py_argo_size
    print(f"   Argo is {json_to_argo_ratio:.2f}x smaller than JSON")
    bytes_saved = json_size - py_argo_size
    percent_saved = (bytes_saved / json_size) * 100
    print(f"   Saves {bytes_saved} bytes ({percent_saved:.1f}% reduction)")

    print(f"\n4. Overall Winner:")
    # Find fastest serialization
    fastest_ser = min(results.items(), key=lambda x: x[1][0])
    print(f"   Fastest Serialization: {fastest_ser[0]} ({fastest_ser[1][0]:.2f} μs)")

    # Find fastest deserialization
    fastest_deser = min(results.items(), key=lambda x: x[1][1])
    print(f"   Fastest Deserialization: {fastest_deser[0]} ({fastest_deser[1][1]:.2f} μs)")

    # Find smallest size
    smallest = min(results.items(), key=lambda x: x[1][2])
    print(f"   Smallest Size: {smallest[0]} ({smallest[1][2]} bytes)")

    print("\n" + "=" * 80)
    print("\nNOTE: The Go+gopy measurements include JSON encode/decode overhead")
    print("      for the Python↔Go interface. Pure Go performance would be faster.")
    print("=" * 80)

if __name__ == "__main__":
    main()
