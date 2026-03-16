#!/bin/bash

set -e

echo "================================================"
echo "Building Argo Go -> Python bindings with gopy"
echo "================================================"

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo ""
echo "Step 1: Installing gopy..."
go install github.com/go-python/gopy@latest

echo ""
echo "Step 2: Installing pybindgen..."
pip install pybindgen

echo ""
echo "Step 3: Installing goimports..."
go install golang.org/x/tools/cmd/goimports@latest

echo ""
echo "Step 4: Cleaning up old builds..."
rm -rf python_pkg

echo ""
echo "Step 5: Building Python package with gopy..."
gopy pkg -output=python_pkg -vm=python3 ./argo

echo ""
echo "Step 6: Installing Python package..."
cd python_pkg
pip install -e .

echo ""
echo "================================================"
echo "Build complete!"
echo "================================================"
echo ""
echo "You can now use the argo package in Python:"
echo "  from argo import Encode, Decode"
echo ""
echo "Run tests with:"
echo "  python test_argo_go.py"
echo ""
echo "Run benchmark with:"
echo "  python benchmark_compare.py"
echo ""
