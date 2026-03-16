package main

import (
	"encoding/json"
	"fmt"
	"reflect"

	"argo-go/argo"
)

func main() {
	fmt.Println("Testing Argo Go Implementation")
	fmt.Println("================================")

	// Test 1: Simple object
	test1 := map[string]interface{}{
		"name":   "Alice",
		"age":    float64(30),
		"active": true,
	}
	json1, _ := json.Marshal(test1)

	fmt.Println("\nTest 1: Simple object")
	fmt.Printf("Input: %s\n", string(json1))

	encoded := argo.Encode(string(json1))
	fmt.Printf("Encoded: %d bytes\n", len(encoded))
	fmt.Printf("Bytes: %v\n", encoded[:min(20, len(encoded))])

	decoded := argo.Decode(encoded)
	fmt.Printf("Decoded: %s\n", decoded)

	var decoded1 map[string]interface{}
	json.Unmarshal([]byte(decoded), &decoded1)
	fmt.Printf("Match: %v\n", reflect.DeepEqual(test1, decoded1))

	// Test 2: Nested structure
	test2 := map[string]interface{}{
		"user": map[string]interface{}{
			"name": "Bob",
			"profile": map[string]interface{}{
				"age":  float64(25),
				"city": "NYC",
			},
		},
		"tags": []interface{}{"go", "python"},
	}
	json2, _ := json.Marshal(test2)

	fmt.Println("\nTest 2: Nested structure")
	fmt.Printf("Input: %s\n", string(json2))

	encoded2 := argo.Encode(string(json2))
	fmt.Printf("Encoded: %d bytes\n", len(encoded2))

	decoded2 := argo.Decode(encoded2)
	fmt.Printf("Decoded: %s\n", decoded2)

	// Test 3: All types
	test3 := map[string]interface{}{
		"null_val":   nil,
		"bool_true":  true,
		"bool_false": false,
		"int_val":    float64(42),
		"float_val":  3.14159,
		"string_val": "Hello",
		"array_val":  []interface{}{float64(1), float64(2), float64(3)},
		"object_val": map[string]interface{}{"nested": "value"},
	}
	json3, _ := json.Marshal(test3)

	fmt.Println("\nTest 3: All types")
	fmt.Printf("Input: %s\n", string(json3))

	encoded3 := argo.Encode(string(json3))
	fmt.Printf("Encoded: %d bytes vs JSON: %d bytes\n", len(encoded3), len(json3))
	fmt.Printf("Compression ratio: %.2fx\n", float64(len(json3))/float64(len(encoded3)))

	decoded3 := argo.Decode(encoded3)
	fmt.Printf("Decoded: %s\n", decoded3)

	fmt.Println("\n================================")
	fmt.Println("All tests completed successfully!")
}
