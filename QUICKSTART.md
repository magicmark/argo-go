# Argo Go Implementation - Quick Start Guide

Get up and running with the Argo Go implementation in under 5 minutes.

## Prerequisites

- Go 1.21+ installed (`go version`)
- Python 3.7+ installed (`python3 --version`)
- pip installed (`pip --version`)

## Installation

```bash
# Navigate to the argo-go directory
cd argo-go

# Run the build script
./build.sh
```

The build script will:
1. Install Go tools (gopy, goimports)
2. Install Python dependencies (pybindgen)
3. Generate Python bindings from Go code
4. Install the argo package in your Python environment

## Quick Test

Test the installation:

```bash
python3 test_argo_go.py
```

You should see all tests passing.

## Basic Usage

### Python

```python
from argo import Encode, Decode
import json

# Your data
data = {
    "name": "Alice",
    "age": 30,
    "score": 95.5,
    "active": True,
    "tags": ["python", "go", "argo"]
}

# Encode to Argo binary format
json_str = json.dumps(data)
argo_bytes = Encode(json_str)
print(f"Encoded {len(json_str)} bytes to {len(argo_bytes)} bytes")

# Decode back to Python
decoded_json = Decode(bytes(argo_bytes))
decoded_data = json.loads(decoded_json)
print(f"Decoded: {decoded_data}")

# Verify round-trip
assert data == decoded_data
print("Success!")
```

### Go (standalone)

```go
package main

import (
    "fmt"
    "argo-go/argo"
)

func main() {
    jsonStr := `{"name":"Alice","age":30}`

    // Encode
    encoded := argo.Encode(jsonStr)
    fmt.Printf("Encoded: %d bytes\n", len(encoded))

    // Decode
    decoded := argo.Decode(encoded)
    fmt.Printf("Decoded: %s\n", decoded)
}
```

## Run Benchmarks

Compare performance against Python Argo, JSON, and CBOR:

```bash
python3 benchmark_compare.py
```

This will show:
- Serialization speed (microseconds per operation)
- Deserialization speed
- Size comparison
- Compression ratios

## What's Different from JSON?

### Size Efficiency

Argo typically achieves 10-30% size reduction vs JSON:

```python
import json
from argo import Encode

data = {"users": [{"name": f"User{i}", "age": 20+i} for i in range(100)]}

json_size = len(json.dumps(data).encode())
argo_size = len(Encode(json.dumps(data)))

print(f"JSON: {json_size} bytes")
print(f"Argo: {argo_size} bytes")
print(f"Savings: {(json_size - argo_size) / json_size * 100:.1f}%")
```

### Binary Format

Argo is a binary format - not human readable like JSON:

```python
# JSON is text
json_str = '{"name":"Alice"}'
print(json_str)  # {"name":"Alice"}

# Argo is binary
argo_bytes = Encode(json_str)
print(argo_bytes)  # b'\x03\x04\x02\x02\x08name\x04\nAlice'
```

### Type Preservation

Both preserve types (int, float, bool, null, string, array, object).

## Common Patterns

### Working with GraphQL

```python
import json
from argo import Encode, Decode

# GraphQL response
graphql_response = {
    "data": {
        "users": [
            {"id": "1", "name": "Alice", "email": "alice@example.com"},
            {"id": "2", "name": "Bob", "email": "bob@example.com"}
        ]
    }
}

# Encode for transmission
encoded = Encode(json.dumps(graphql_response))

# ... send over network ...

# Decode on client
decoded = json.loads(Decode(encoded))
users = decoded["data"]["users"]
```

### File Storage

```python
import json
from argo import Encode, Decode

# Save to file
data = {"config": "value"}
with open("data.argo", "wb") as f:
    f.write(bytes(Encode(json.dumps(data))))

# Load from file
with open("data.argo", "rb") as f:
    loaded = json.loads(Decode(f.read()))
```

## Troubleshooting

### Import Error

```
ImportError: No module named 'argo'
```

**Solution:** Run `./build.sh` to build and install the package.

### gopy not found

```
bash: gopy: command not found
```

**Solution:** Add Go bin to PATH:
```bash
export PATH=$PATH:$HOME/go/bin
```

### Build fails with module errors

**Solution:** Make sure you're in the `argo-go` directory when running `build.sh`.

## Next Steps

- Read the full [README.md](README.md) for implementation details
- Run benchmarks to see performance characteristics
- Integrate into your Python application
- Compare with pure Python Argo implementation in `../argo-python`

## Performance Tips

1. **Batch operations**: Encode/decode multiple items at once when possible
2. **Reuse buffers**: The Go implementation is efficient with memory
3. **Profile your use case**: Run benchmarks with your actual data

## More Examples

See `test_argo_go.py` for comprehensive examples including:
- Nested objects
- Large arrays
- Unicode strings
- Edge cases (empty arrays, null values)
- Number handling (integers vs floats)
