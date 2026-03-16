package argo

import (
	"bytes"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"math"
)

const headerByte = 0x03 // bits 0 and 1 set (InlineEverything + SelfDescribing)

// Type markers for the self-describing format.
const (
	typeNull  int64 = -1
	typeFalse int64 = 0
	typeTrue  int64 = 1
	typeObj   int64 = 2
	typeList  int64 = 3
	typeStr   int64 = 4
	typeBytes int64 = 5
	typeInt   int64 = 6
	typeFloat int64 = 7
)

// Encode takes a JSON string and returns Argo self-describing bytes.
// The input is JSON because gopy can easily pass strings between Python and Go.
func Encode(jsonStr string) []byte {
	var data interface{}
	decoder := json.NewDecoder(bytes.NewReader([]byte(jsonStr)))
	decoder.UseNumber()
	if err := decoder.Decode(&data); err != nil {
		panic(fmt.Sprintf("Failed to parse JSON: %v", err))
	}

	buf := bytes.NewBuffer(make([]byte, 0, len(jsonStr)))
	buf.WriteByte(headerByte)
	encodeDesc(buf, data)
	return buf.Bytes()
}

// Decode takes Argo self-describing bytes and returns a JSON string.
func Decode(data []byte) string {
	if len(data) == 0 {
		panic("Empty data")
	}
	if data[0] != headerByte {
		panic(fmt.Sprintf("Invalid header: expected 0x%02x, got 0x%02x", headerByte, data[0]))
	}
	value, _ := decodeDesc(data, 1)
	jsonBytes, err := json.Marshal(value)
	if err != nil {
		panic(fmt.Sprintf("Failed to marshal to JSON: %v", err))
	}
	return string(jsonBytes)
}

// writeLabel writes a zig-zag encoded variable-length integer.
func writeLabel(buf *bytes.Buffer, value int64) {
	zigzag := uint64(value<<1) ^ uint64(value>>63)
	for {
		b := byte(zigzag & 0x7F)
		zigzag >>= 7
		if zigzag != 0 {
			b |= 0x80
		}
		buf.WriteByte(b)
		if zigzag == 0 {
			break
		}
	}
}

// readLabel reads a variable-length integer and zig-zag decodes it.
func readLabel(data []byte, offset int) (int64, int) {
	var zigzag uint64
	shift := uint(0)
	pos := offset
	for {
		if pos >= len(data) {
			panic("Unexpected end of data reading label")
		}
		b := data[pos]
		pos++
		zigzag |= uint64(b&0x7F) << shift
		shift += 7
		if (b & 0x80) == 0 {
			break
		}
	}
	value := int64((zigzag >> 1) ^ (-(zigzag & 1)))
	return value, pos
}

// safeInt converts an int64 length to int, panicking on negative values.
func safeInt(n int64) int {
	if n < 0 {
		panic(fmt.Sprintf("Invalid negative length: %d", n))
	}
	return int(n)
}

// writeFloat64 writes a float64 in little-endian format without reflection.
func writeFloat64(buf *bytes.Buffer, v float64) {
	var b [8]byte
	binary.LittleEndian.PutUint64(b[:], math.Float64bits(v))
	buf.Write(b[:])
}

// encodeDesc encodes a value in DESC (self-describing) format.
func encodeDesc(buf *bytes.Buffer, value interface{}) {
	if value == nil {
		writeLabel(buf, typeNull)
		return
	}

	switch v := value.(type) {
	case bool:
		if v {
			writeLabel(buf, typeTrue)
		} else {
			writeLabel(buf, typeFalse)
		}

	case string:
		writeLabel(buf, typeStr)
		writeLabel(buf, int64(len(v)))
		buf.WriteString(v)

	case json.Number:
		if intVal, err := v.Int64(); err == nil {
			writeLabel(buf, typeInt)
			writeLabel(buf, intVal)
		} else {
			floatVal, err := v.Float64()
			if err != nil {
				panic(fmt.Sprintf("Failed to parse number %q: %v", v.String(), err))
			}
			writeLabel(buf, typeFloat)
			writeFloat64(buf, floatVal)
		}

	case float64:
		writeLabel(buf, typeFloat)
		writeFloat64(buf, v)

	case []interface{}:
		writeLabel(buf, typeList)
		writeLabel(buf, int64(len(v)))
		for _, item := range v {
			encodeDesc(buf, item)
		}

	case map[string]interface{}:
		writeLabel(buf, typeObj)
		writeLabel(buf, int64(len(v)))
		for key, val := range v {
			writeLabel(buf, int64(len(key)))
			buf.WriteString(key)
			encodeDesc(buf, val)
		}

	default:
		panic(fmt.Sprintf("Unsupported type: %T", v))
	}
}

// decodeDesc decodes a DESC value and returns the value and new offset.
func decodeDesc(data []byte, offset int) (interface{}, int) {
	typeMarker, pos := readLabel(data, offset)

	switch typeMarker {
	case typeNull:
		return nil, pos

	case typeFalse:
		return false, pos

	case typeTrue:
		return true, pos

	case typeObj:
		fieldCount := safeInt(readLabelAt(data, &pos))
		obj := make(map[string]interface{}, fieldCount)
		for i := 0; i < fieldCount; i++ {
			nameLen := safeInt(readLabelAt(data, &pos))
			if pos+nameLen > len(data) {
				panic("Unexpected end of data reading object field name")
			}
			fieldName := string(data[pos : pos+nameLen])
			pos += nameLen
			var fieldValue interface{}
			fieldValue, pos = decodeDesc(data, pos)
			obj[fieldName] = fieldValue
		}
		return obj, pos

	case typeList:
		count := safeInt(readLabelAt(data, &pos))
		list := make([]interface{}, count)
		for i := 0; i < count; i++ {
			list[i], pos = decodeDesc(data, pos)
		}
		return list, pos

	case typeStr:
		strLen := safeInt(readLabelAt(data, &pos))
		if pos+strLen > len(data) {
			panic("Unexpected end of data reading string")
		}
		str := string(data[pos : pos+strLen])
		return str, pos + strLen

	case typeBytes:
		bytesLen := safeInt(readLabelAt(data, &pos))
		if pos+bytesLen > len(data) {
			panic("Unexpected end of data reading bytes")
		}
		result := make([]byte, bytesLen)
		copy(result, data[pos:pos+bytesLen])
		return result, pos + bytesLen

	case typeInt:
		intVal, newPos := readLabel(data, pos)
		return float64(intVal), newPos

	case typeFloat:
		if pos+8 > len(data) {
			panic("Unexpected end of data reading float")
		}
		floatVal := math.Float64frombits(binary.LittleEndian.Uint64(data[pos : pos+8]))
		return floatVal, pos + 8

	default:
		panic(fmt.Sprintf("Unknown type marker: %d", typeMarker))
	}
}

// readLabelAt reads a label and advances the position pointer in place.
func readLabelAt(data []byte, pos *int) int64 {
	val, newPos := readLabel(data, *pos)
	*pos = newPos
	return val
}

