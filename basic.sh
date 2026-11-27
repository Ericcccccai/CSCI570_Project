#!/bin/bash
# Compile and run the basic version:  ./basic.sh input.txt output.txt
DIR="$(cd "$(dirname "$0")" && pwd)"
g++ -O2 -std=c++11 -o "$DIR/basic" "$DIR/basic.cpp"
"$DIR/basic" "$1" "$2"
