#!/usr/bin/env python3
"""
Simple example demonstrating Argo Go encoding/decoding via Python.

This shows the basic workflow:
1. Python data → JSON string
2. JSON string → Argo bytes (via Go)
3. Argo bytes → JSON string (via Go)
4. JSON string → Python data

Run this after running ./build.sh
"""

import json
import sys

try:
    from argo import Encode, Decode
except ImportError:
    print("ERROR: Cannot import argo module.")
    print("Please run ./build.sh first to build and install the Go bindings.")
    sys.exit(1)

def main():
    print("=" * 60)
    print("Argo Go Implementation - Simple Example")
    print("=" * 60)

    # Example 1: Simple object
    print("\n1. Simple Object:")
    print("-" * 60)
    data1 = {
        "name": "Alice",
        "age": 30,
        "email": "alice@example.com"
    }
    print(f"Original: {data1}")

    # Encode
    json_str = json.dumps(data1)
    argo_bytes = Encode(json_str)
    print(f"JSON size: {len(json_str)} bytes")
    print(f"Argo size: {len(argo_bytes)} bytes")
    print(f"Savings: {len(json_str) - len(argo_bytes)} bytes ({(1 - len(argo_bytes)/len(json_str))*100:.1f}%)")

    # Decode
    decoded_json = Decode(bytes(argo_bytes))
    decoded_data = json.loads(decoded_json)
    print(f"Decoded: {decoded_data}")
    print(f"Match: {data1 == decoded_data}")

    # Example 2: Nested structure
    print("\n2. Nested Structure with Arrays:")
    print("-" * 60)
    data2 = {
        "user": {
            "id": 123,
            "name": "Bob Smith",
            "roles": ["admin", "user", "moderator"]
        },
        "metadata": {
            "created": "2026-03-16",
            "version": 1.5
        }
    }
    print(f"Original: {json.dumps(data2, indent=2)}")

    json_str2 = json.dumps(data2)
    argo_bytes2 = Encode(json_str2)
    decoded_json2 = Decode(bytes(argo_bytes2))
    decoded_data2 = json.loads(decoded_json2)

    print(f"\nJSON size: {len(json_str2)} bytes")
    print(f"Argo size: {len(argo_bytes2)} bytes")
    print(f"Decoded matches: {data2 == decoded_data2}")

    # Example 3: All types
    print("\n3. All Argo Types:")
    print("-" * 60)
    data3 = {
        "null": None,
        "boolean_true": True,
        "boolean_false": False,
        "integer": 42,
        "float": 3.14159,
        "string": "Hello, Argo!",
        "array": [1, 2, 3, 4, 5],
        "object": {"nested": "value"}
    }

    for key, value in data3.items():
        single = {key: value}
        json_str3 = json.dumps(single)
        argo_bytes3 = Encode(json_str3)
        decoded_json3 = Decode(bytes(argo_bytes3))
        decoded3 = json.loads(decoded_json3)

        print(f"{key:20s}: JSON={len(json_str3):3d}b, Argo={len(argo_bytes3):3d}b, "
              f"Match={single == decoded3}")

    # Example 4: Large array
    print("\n4. Large Array (100 users):")
    print("-" * 60)
    data4 = {
        "users": [
            {
                "id": i,
                "name": f"User{i}",
                "email": f"user{i}@example.com",
                "active": i % 2 == 0
            }
            for i in range(100)
        ]
    }

    json_str4 = json.dumps(data4)
    argo_bytes4 = Encode(json_str4)
    decoded_json4 = Decode(bytes(argo_bytes4))
    decoded_data4 = json.loads(decoded_json4)

    print(f"Users: {len(data4['users'])}")
    print(f"JSON size: {len(json_str4)} bytes")
    print(f"Argo size: {len(argo_bytes4)} bytes")
    print(f"Compression: {len(json_str4)/len(argo_bytes4):.2f}x")
    print(f"Decoded matches: {data4 == decoded_data4}")

    # Example 5: Binary inspection
    print("\n5. Binary Format Inspection:")
    print("-" * 60)
    simple = {"x": 1}
    json_simple = json.dumps(simple)
    argo_simple = Encode(json_simple)

    print(f"JSON: {json_simple}")
    print(f"JSON bytes: {json_simple.encode()}")
    print(f"JSON hex: {json_simple.encode().hex()}")
    print(f"\nArgo bytes: {bytes(argo_simple)}")
    print(f"Argo hex: {bytes(argo_simple).hex()}")
    print(f"\nArgo structure:")
    print(f"  03        - Header (InlineEverything + SelfDescribing)")
    print(f"  04        - Type marker: Object (2)")
    print(f"  02        - Field count: 1")
    print(f"  02        - Key length: 1")
    print(f"  78        - Key: 'x'")
    print(f"  0c        - Type marker: Int (6)")
    print(f"  02        - Value: 1 (zig-zag encoded)")

    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("- Run ./test_argo_go.py for comprehensive tests")
    print("- Run ./benchmark_compare.py for performance comparison")
    print("- See README.md for full documentation")

if __name__ == "__main__":
    main()
