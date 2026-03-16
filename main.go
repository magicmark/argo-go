package main

/*
#include <stdlib.h>
*/
import "C"
import (
	"unsafe"

	"argo-go/argo"
)

//export ArgoEncode
func ArgoEncode(jsonStr *C.char, outLen *C.int) *C.char {
	goStr := C.GoString(jsonStr)
	result := argo.Encode(goStr)
	*outLen = C.int(len(result))
	return (*C.char)(C.CBytes(result))
}

//export ArgoDecode
func ArgoDecode(data *C.char, dataLen C.int) *C.char {
	goData := C.GoBytes(unsafe.Pointer(data), dataLen)
	jsonStr := argo.Decode(goData)
	return C.CString(jsonStr)
}

//export ArgoFree
func ArgoFree(ptr *C.char) {
	C.free(unsafe.Pointer(ptr))
}

func main() {}
