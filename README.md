# Argo Go Implementation with Python Bindings

A high-performance Go implementation of the Argo binary serialization format, exposed to Python via gopy.

## What is Argo?

Argo is a compact binary serialization format for GraphQL responses. This implementation supports **self-describing (DESC)** mode, which prefixes each value with a type marker.

## Architecture

```
┌─────────────────┐
│  Python Code    │
│  import argo    │
└────────┬────────┘
         │
    ┌────▼────────────────┐
    │  gopy Bindings      │
    │  (auto-generated)   │
    └────┬────────────────┘
         │
    ┌────▼────────────────┐
    │  Go Implementation  │
    │  argo/argo.go       │
    └─────────────────────┘
```

## Installation

Run the build script to compile the Go code and generate Python bindings:

```bash
./build.sh
```

This will:
1. Install gopy, goimports, and pybindgen
2. Build the Python package from Go code
3. Install the package in your Python environment

## Usage

```python
from argo import Encode, Decode
import json

# Serialize data to Argo binary format
data = {"name": "Alice", "age": 30, "active": True}
argo_bytes = Encode(json.dumps(data))

# Deserialize back to Python
decoded_json = Decode(bytes(argo_bytes))
decoded_data = json.loads(decoded_json)
```

## API

### `Encode(jsonStr: str) -> bytes`

Encodes a JSON string into Argo self-describing binary format.

**Parameters:**
- `jsonStr`: A valid JSON string

**Returns:**
- Byte array containing Argo-encoded data

**Example:**
```python
encoded = Encode('{"name": "Alice", "age": 30}')
```

### `Decode(data: bytes) -> str`

Decodes Argo self-describing binary data into a JSON string.

**Parameters:**
- `data`: Argo-encoded byte array

**Returns:**
- JSON string representation of the data

**Example:**
```python
json_str = Decode(encoded_bytes)
data = json.loads(json_str)
```

## Testing

Run the test suite:

```bash
python test_argo_go.py
```

This tests round-trip encoding/decoding with various data types:
- Null, booleans, integers, floats
- Strings (including Unicode)
- Arrays and nested structures
- Objects with various field types

## Benchmarking

Compare Go, Python, JSON, and CBOR performance:

```bash
python benchmark_compare.py
```

This benchmark:
- Tests serialization and deserialization performance
- Compares size efficiency
- Uses a realistic 20-user payload with nested structures
- Runs 1000 iterations for accurate timing

## Implementation Details

### Type Markers (DESC Mode)

| Marker | Type    | Encoding                                      |
|--------|---------|-----------------------------------------------|
| -1     | Null    | No additional data                            |
| 0      | False   | No additional data                            |
| 1      | True    | No additional data                            |
| 2      | Object  | Field count + (field name, field value) pairs |
| 3      | List    | Count + elements                              |
| 4      | String  | Byte length + UTF-8 bytes                     |
| 5      | Bytes   | Byte length + raw bytes                       |
| 6      | Int     | Zig-zag encoded varint                        |
| 7      | Float   | 8-byte IEEE 754 (little-endian)               |

### Variable-Length Integer Encoding

Argo uses zig-zag encoding followed by varint encoding:

1. **Zig-zag encode**: Maps signed integers to unsigned
   - `n >= 0 ? n << 1 : (n << 1) ^ (~0)`
2. **Varint encode**: 7 bits per byte, MSB=1 means more bytes

### Message Structure

```
┌──────────┬─────────────────┐
│  Header  │   Payload       │
│  (0x03)  │   (DESC)        │
└──────────┴─────────────────┘
```

- **Header**: `0x03` = InlineEverything + SelfDescribing mode
- **Payload**: Recursively encoded DESC values

## Files

- `argo/argo.go` - Core Go implementation
- `argo/go.mod` - Go module definition
- `build.sh` - Build script for Python bindings
- `test_argo_go.py` - Test suite
- `benchmark_compare.py` - Performance comparison

## Performance Notes

The gopy bindings add some overhead due to JSON conversion at the Python↔Go interface:

```
Python → json.dumps() → Go Encode() → Argo bytes
Argo bytes → Go Decode() → json.loads() → Python
```

For pure Go performance, the overhead would be eliminated. Despite this, the Go implementation is typically faster than pure Python for complex payloads.

## Requirements

- Go 1.21 or later
- Python 3.7+
- pip (for installing Python packages)

## Troubleshooting

**gopy not found:**
```bash
export PATH=$PATH:$HOME/go/bin
```

**Module import errors:**
Make sure you ran `./build.sh` and it completed successfully.

**Build fails:**
Ensure Go and Python are properly installed and in your PATH.
# argo-go
