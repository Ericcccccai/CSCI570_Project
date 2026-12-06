#!/bin/bash
# Compile and run the efficient version: ./efficient.sh input.txt output.txt
if [ "$#" -ne 2 ]; then
    printf 'Usage: %s INPUT OUTPUT\n' "$0" >&2
    exit 2
fi
if [ ! -f "$1" ] || [ ! -r "$1" ]; then
    printf 'Cannot read input file: %s\n' "$1" >&2
    exit 2
fi
DIR="$(cd -- "$(dirname -- "$0")" && pwd)" || exit $?
g++ -O2 -std=c++11 -o "$DIR/efficient" "$DIR/efficient.cpp" || exit $?
exec "$DIR/efficient" "$1" "$2"
