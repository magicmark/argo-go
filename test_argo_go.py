#!/usr/bin/env python3
"""
Test script for Argo Go implementation via gopy bindings.
Tests round-trip encoding/decoding with various data types.
"""

import json
import sys

try:
    from argo import Encode, Decode
except ImportError:
    print("ERROR: Cannot import argo module.")
    print("Please run build.sh first to build and install the Go bindings.")
    sys.exit(1)

def test_roundtrip(name, data):
    """Test encoding and decoding a data structure."""
    print(f"\nTest: {name}")
    print(f"Original: {data}")

    try:
        # Encode
        json_str = json.dumps(data)
        encoded = Encode(json_str)
        print(f"Encoded: {len(encoded)} bytes")

        # Decode
        decoded_json = Decode(bytes(encoded))
        decoded = json.loads(decoded_json)
        print(f"Decoded:  {decoded}")

        # Compare
        if decoded == data:
            print("✓ PASS: Round-trip successful")
        else:
            print("✗ FAIL: Data mismatch")
            return False

        # Size comparison
        json_size = len(json_str.encode())
        argo_size = len(encoded)
        ratio = json_size / argo_size if argo_size > 0 else 0
        print(f"Size: Argo={argo_size} bytes, JSON={json_size} bytes, Ratio={ratio:.2f}x")

        return True
    except Exception as e:
        print(f"✗ FAIL: Exception: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("Argo Go Implementation Test Suite")
    print("=" * 60)

    tests = [
        ("Null", None),
        ("Boolean True", True),
        ("Boolean False", False),
        ("Integer", 42),
        ("Negative Integer", -100),
        ("Float", 3.14159),
        ("String", "Hello, Argo!"),
        ("Empty String", ""),
        ("Empty Array", []),
        ("Empty Object", {}),
        ("Simple Array", [1, 2, 3, 4, 5]),
        ("Mixed Array", [1, "two", 3.0, True, None]),
        ("Simple Object", {"name": "Alice", "age": 30}),
        ("Nested Object", {
            "user": {
                "name": "Bob",
                "email": "bob@example.com",
                "profile": {
                    "age": 25,
                    "city": "New York"
                }
            }
        }),
        ("Complex Structure", {
            "name": "Alice",
            "age": 30,
            "score": 95.5,
            "active": True,
            "tags": ["a", "b", "c"],
            "address": None,
            "metadata": {
                "created": "2026-01-01",
                "updated": "2026-03-16"
            }
        }),
        ("Large Numbers", {
            "int32_max": 2147483647,
            "int64_max": 9223372036854775807,
            "negative": -9223372036854775808,
            "float": 1.7976931348623157e+308
        }),
        ("Unicode", {
            "english": "Hello",
            "emoji": "👋🌍",
            "chinese": "你好",
            "japanese": "こんにちは",
            "arabic": "مرحبا"
        })
    ]

    passed = 0
    failed = 0

    for name, data in tests:
        if test_roundtrip(name, data):
            passed += 1
        else:
            failed += 1

    print("\n" + "=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)

    if failed == 0:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {failed} test(s) failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())
