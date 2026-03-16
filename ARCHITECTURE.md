# Argo Go Implementation - Architecture

## Overview

This implementation provides a high-performance Argo binary serialization library written in Go and exposed to Python via gopy bindings.

## Directory Structure

```
argo-go/
├── argo/
│   ├── argo.go           # Core Go implementation (267 lines)
│   └── go.mod            # Go module definition
├── build.sh              # Build script for Python bindings
├── test_argo_go.py       # Python test suite (130 lines)
├── benchmark_compare.py  # Performance comparison (223 lines)
├── test_basic.go         # Go native test
├── go.mod                # Root Go module
├── README.md             # Full documentation
├── QUICKSTART.md         # Quick start guide
└── ARCHITECTURE.md       # This file
```

## Component Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Python Application                       │
│  (Uses: from argo import Encode, Decode)                    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ Python-Go Interface
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    gopy Bindings                             │
│  (Auto-generated C/Python interface)                        │
│  - Type conversion (Python ↔ Go)                            │
│  - Memory management                                         │
│  - Error handling                                            │
└────────────────────────┬────────────────────────────────────┘
                         │
                         │ Go Function Calls
                         │
┌────────────────────────▼────────────────────────────────────┐
│                  Go Core (argo.go)                           │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Encode(jsonStr string) []byte                        │  │
│  │  1. Parse JSON → interface{} with json.Number        │  │
│  │  2. Write header (0x03)                              │  │
│  │  3. encodeDesc() → recursively encode                │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Decode(data []byte) string                           │  │
│  │  1. Read header                                       │  │
│  │  2. decodeDesc() → recursively decode                │  │
│  │  3. Marshal to JSON string                           │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Helper Functions                                      │  │
│  │  - writeLabel(buf, value) - zig-zag + varint encode │  │
│  │  - readLabel(data, offset) - varint + zig-zag decode│  │
│  │  - encodeDesc(buf, value) - recursive DESC encoder   │  │
│  │  - decodeDesc(data, offset) - recursive DESC decoder │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## Data Flow

### Encoding Path (Python → Argo bytes)

```
Python dict/list
      ↓
json.dumps()
      ↓
JSON string
      ↓
[gopy interface]
      ↓
Go: json.NewDecoder().UseNumber().Decode()
      ↓
interface{} with json.Number types
      ↓
Write header (0x03)
      ↓
encodeDesc() recursively:
  - Check type
  - Write type marker (zig-zag encoded)
  - Write value data
      ↓
[]byte (Argo binary)
      ↓
[gopy interface]
      ↓
Python bytes
```

### Decoding Path (Argo bytes → Python)

```
Python bytes
      ↓
[gopy interface]
      ↓
Go []byte
      ↓
Read header (verify 0x03)
      ↓
decodeDesc() recursively:
  - Read type marker (zig-zag decode)
  - Read value data
  - Return interface{}
      ↓
json.Marshal()
      ↓
JSON string
      ↓
[gopy interface]
      ↓
Python string
      ↓
json.loads()
      ↓
Python dict/list
```

## Type Mapping

### Python → Go → Argo

| Python Type | Go Type        | Argo Marker | Argo Encoding                    |
|-------------|----------------|-------------|-----------------------------------|
| None        | nil            | -1          | Just the marker                  |
| False       | false          | 0           | Just the marker                  |
| True        | true           | 1           | Just the marker                  |
| int         | json.Number    | 6           | Marker + zig-zag varint          |
| float       | float64        | 7           | Marker + 8-byte IEEE754          |
| str         | string         | 4           | Marker + length + UTF-8 bytes    |
| list        | []interface{}  | 3           | Marker + count + elements        |
| dict        | map[string]any | 2           | Marker + count + key-val pairs   |

### Argo → Go → Python

| Argo Marker | Go Type        | Python Type |
|-------------|----------------|-------------|
| -1          | nil            | None        |
| 0           | false          | False       |
| 1           | true           | True        |
| 6           | float64        | int/float   |
| 7           | float64        | float       |
| 4           | string         | str         |
| 3           | []interface{}  | list        |
| 2           | map[string]any | dict        |

## Key Implementation Details

### 1. Zig-Zag Encoding

Efficiently encodes signed integers by mapping them to unsigned:

```go
// Encode
if value >= 0 {
    zigzag = uint64(value << 1)
} else {
    zigzag = uint64((value << 1) ^ ^int64(0))
}

// Decode
value = int64((zigzag >> 1) ^ (-(zigzag & 1)))
```

**Why?** Small magnitude numbers (positive or negative) encode to small values.

### 2. Variable-Length Integer (Varint)

7 bits of data per byte, MSB indicates continuation:

```go
// Encode
for {
    b := byte(zigzag & 0x7F)
    zigzag >>= 7
    if zigzag != 0 {
        b |= 0x80  // Set MSB = more bytes follow
    }
    buf.WriteByte(b)
    if zigzag == 0 {
        break
    }
}
```

**Why?** Small numbers use fewer bytes (1-2 bytes for most integers).

### 3. json.Number Usage

The encoder uses `json.NewDecoder().UseNumber()` to preserve integer/float distinction:

```go
decoder := json.NewDecoder(bytes.NewReader([]byte(jsonStr)))
decoder.UseNumber()  // Keeps numbers as json.Number, not float64
decoder.Decode(&data)
```

Then checks if it can be parsed as int64:

```go
case json.Number:
    if intVal, err := v.Int64(); err == nil {
        // Encode as Int (marker 6)
    } else {
        // Encode as Float (marker 7)
    }
```

**Why?** Argo has separate int and float types, unlike JSON which only has "number".

### 4. Recursive DESC Encoding

Each value is self-describing with a type marker:

```
Object: [2] [field_count] [name1][value1] [name2][value2] ...
List:   [3] [count] [value1] [value2] ...
String: [4] [length] [utf8_bytes]
```

The encoder recursively processes nested structures.

## Performance Characteristics

### Time Complexity

- **Encoding**: O(n) where n = total number of values
- **Decoding**: O(n) where n = total number of values
- **Zig-zag encode/decode**: O(1)
- **Varint encode/decode**: O(log value) bytes

### Space Complexity

- **Encoding buffer**: O(output size)
- **Decoding**: O(input size) + O(output structure)

### Size Comparison

Typical compression vs JSON:
- **Simple objects**: 10-20% smaller
- **Numeric arrays**: 20-30% smaller
- **Nested structures**: 15-25% smaller
- **String-heavy data**: 5-15% smaller

## gopy Integration

### Build Process

```bash
gopy pkg -output=python_pkg -vm=python3 ./argo
```

This generates:
1. C wrapper code for Go functions
2. Python extension module (.so file)
3. Python wrapper code
4. setup.py for installation

### Interface Overhead

The Python↔Go boundary requires conversion:

```python
# Python side
data = {"key": "value"}
encoded = Encode(json.dumps(data))  # ← JSON conversion overhead
decoded = json.loads(Decode(encoded))  # ← JSON conversion overhead
```

**Cost**: ~10-20μs per JSON conversion for typical payloads.

**Alternative**: Pure Go server would avoid this overhead entirely.

## Testing Strategy

### Unit Tests (test_argo_go.py)

- Type coverage: null, bool, int, float, string, array, object
- Edge cases: empty arrays/objects, large numbers, Unicode
- Round-trip verification
- Size comparisons

### Benchmark Tests (benchmark_compare.py)

- 1000 iterations for statistical accuracy
- Real-world 20-user payload with nested structures
- Comparison with JSON, CBOR, Python Argo
- Metrics: serialize time, deserialize time, size

### Go Native Tests (test_basic.go)

- Direct Go testing without Python overhead
- Verifies core encoding logic
- Useful for debugging

## Security Considerations

1. **Input validation**: Panics on invalid input (caught by gopy)
2. **Memory bounds**: All buffer reads check bounds
3. **Integer overflow**: Uses int64 with proper range checks
4. **No unsafe code**: Pure Go, memory-safe

## Future Enhancements

### Possible Optimizations

1. **Buffer pooling**: Reuse buffers for repeated encode/decode
2. **Streaming API**: Encode/decode without full buffering
3. **Zero-copy slicing**: Use pointers for nested structures
4. **SIMD varint**: Faster varint encoding on supported platforms

### Additional Features

1. **Wire mode support**: Fixed schemas, blocks, back-references
2. **Schema validation**: Verify against GraphQL schema
3. **Pretty printing**: Human-readable Argo dump for debugging
4. **Incremental parsing**: Parse as data arrives

### Alternative Bindings

1. **CGO direct**: Avoid gopy overhead
2. **WASM**: Run in browser or edge runtime
3. **Native Python extension**: C extension for maximum speed

## Comparison with Python Implementation

| Aspect          | Go Implementation       | Python Implementation    |
|-----------------|-------------------------|--------------------------|
| Speed           | Faster (native code)    | Slower (interpreted)     |
| Memory          | Lower (compiled)        | Higher (objects)         |
| Portability     | Requires compilation    | Pure Python              |
| Installation    | build.sh + gopy         | pip install              |
| Integration     | JSON conversion layer   | Native Python types      |
| Debugging       | More difficult          | Easier (pure Python)     |

## References

- Argo specification: [Self-describing mode documentation]
- gopy: https://github.com/go-python/gopy
- Variable-length integers: Protocol Buffers varint encoding
- Zig-zag encoding: Protocol Buffers zigzag encoding
