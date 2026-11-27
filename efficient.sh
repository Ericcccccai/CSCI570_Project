#!/bin/bash
# Compile and run the memory-efficient version:  ./efficient.sh input.txt output.txt
DIR="$(cd "$(dirname "$0")" && pwd)"
g++ -O2 -std=c++11 -o "$DIR/efficient" "$DIR/efficient.cpp"
"$DIR/efficient" "$1" "$2"
