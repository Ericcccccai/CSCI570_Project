#!/usr/bin/env python3
"""
CSCI 570 project - test script for the group (not part of the submission).

Put this file in the project folder, next to basic.cpp, efficient.cpp,
basic.sh, efficient.sh and the SampleTestCases folder. Copy the Datapoints
folder there too to also test in1.txt ... in15.txt. Then run:

    python3 run_tests.py

For every test input it runs both programs and checks that:
  1. the output file has the 5 lines the handout asks for;
  2. the alignment is valid: only A, C, G, T and _, both lines the same
     length, no column with a gap on both sides, and removing the gaps gives
     back the two input strings;
  3. the printed cost is the cost of the printed alignment;
  4. the cost is optimal: it matches the sample's expected output or an
     independent DP written below, and basic == efficient;
  5. the program prints nothing and finishes within TIME_LIMIT seconds.
It also runs basic.sh and efficient.sh once, runs the efficient version on two
strings of length 19456 (its limit is 20000), and checks that the efficient
version uses less memory than the basic one on the largest input.

Everything the script writes goes into the test_files folder. Leave that
folder, this script and the compiled basic / efficient programs out of the
submission zip.
"""
import glob
import math
import os
import random
import re
import signal
import subprocess
import sys

DELTA = 30
INDEX = {'A': 0, 'C': 1, 'G': 2, 'T': 3}
ALPHA = [[0, 110, 48, 94], [110, 0, 118, 48], [48, 118, 0, 110], [94, 48, 110, 0]]
TIME_LIMIT = 120  # seconds per run (the graders kill programs that hang)
HERE = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(HERE, 'test_files', 'inputs')
OUTPUT_DIR = os.path.join(HERE, 'test_files', 'outputs')

# Efficient version only: two strings of length 19456. The expected cost was
# computed separately with a plain two-row DP (cost only).
STRESS_X = ('ACTGACTGGTCAGTACGTA', [3, 15, 30, 61, 100, 250, 400, 1000, 2000, 5000])
STRESS_Y = ('TTAGCGCATGACCTAGGCA', [7, 2, 50, 120, 9, 333, 1111, 70, 4000, 9000])
STRESS_COST = 346584


def generate(path):
    """Builds the two strings from an input file, independently of the C++ code."""
    with open(path, encoding='latin-1') as f:
        lines = [re.sub(r'[^A-Za-z0-9]', '', line).upper() for line in f]
    lines = [line for line in lines if line]
    strings, pos = [], 0
    for _ in range(2):
        s = lines[pos]
        pos += 1
        while pos < len(lines) and lines[pos][0].isdigit():
            n = int(lines[pos])
            pos += 1
            s = s[:n + 1] + s + s[n + 1:]  # insert a copy of s right after index n
        strings.append(s)
    return strings


def optimal_cost(x, y):
    """Independent DP for the optimal cost (two rows, cost only)."""
    prev = [j * DELTA for j in range(len(y) + 1)]
    for i in range(1, len(x) + 1):
        cur = [i * DELTA] + [0] * len(y)
        row = ALPHA[INDEX[x[i - 1]]]
        for j in range(1, len(y) + 1):
            cur[j] = min(prev[j - 1] + row[INDEX[y[j - 1]]], prev[j] + DELTA, cur[j - 1] + DELTA)
        prev = cur
    return prev[-1]


def check_output(x, y, path):
    """Checks one output file. Returns (cost, time, memory, list of problems)."""
    with open(path) as f:
        lines = f.read().splitlines()
    if len(lines) != 5:
        return None, None, None, [f'the output has {len(lines)} lines instead of 5']
    try:
        cost, time_ms, memory = int(lines[0]), float(lines[3]), float(lines[4])
    except ValueError:
        return None, None, None, ['line 1 must be an integer and lines 4-5 must be numbers']
    a, b = lines[1], lines[2]
    problems = []
    if not math.isfinite(time_ms) or time_ms < 0:
        problems.append('runtime must be finite and nonnegative')
    if not math.isfinite(memory) or memory <= 0:
        problems.append('memory must be finite and positive')
    if not re.fullmatch(r'[ACGT_]*', a + b):
        problems.append('the alignment has characters other than A, C, G, T and _')
    if len(a) != len(b):
        problems.append('the two alignment lines have different lengths')
    if a.replace('_', '') != x or b.replace('_', '') != y:
        problems.append('removing the gaps does not give back the input strings')
    if any(p == '_' and q == '_' for p, q in zip(a, b)):
        problems.append('a column has a gap on both sides')
    if not problems:
        actual = sum(DELTA if '_' in (p, q) else ALPHA[INDEX[p]][INDEX[q]] for p, q in zip(a, b))
        if actual != cost:
            problems.append(f'the printed cost is {cost} but the printed alignment costs {actual}')
    return cost, time_ms, memory, problems


def run(command):
    """Runs a command. Returns (exit code, stdout, stderr); exit code None = too slow.

    The command is started by a small bash process, the way the graders start
    basic.sh. (On Linux, a program started directly from Python would count
    Python's own memory, about 13 MB, in its peak memory.)
    """
    proc = subprocess.Popen(['bash', '-c', '"$@"; exit $?', 'bash'] + command,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return None, '', ''
    return proc.returncode, stdout, stderr


def compile_programs():
    try:
        version = subprocess.run(['g++', '--version'], capture_output=True, text=True).stdout
    except FileNotFoundError:
        sys.exit('g++ was not found. On a Mac, install it with: xcode-select --install')
    print('Compiler:', version.splitlines()[0] if version else 'g++')
    for name in ('basic', 'efficient'):
        source = os.path.join(HERE, name + '.cpp')
        if not os.path.exists(source):
            sys.exit(f'{name}.cpp was not found next to run_tests.py')
        result = subprocess.run(['g++', '-O2', '-std=c++11', '-o', os.path.join(HERE, name), source],
                                capture_output=True, text=True)
        if result.returncode != 0:
            sys.exit(f'Compiling {name}.cpp failed:\n{result.stderr}')


def write_input(name, parts):
    """Writes an input file from [(base string, indices), (base string, indices)]."""
    path = os.path.join(INPUT_DIR, name + '.txt')
    with open(path, 'w') as f:
        for base, indices in parts:
            f.write(base + '\n' + ''.join(f'{i}\n' for i in indices))
    return path


def generated_tests():
    """Edge cases, small random cases, a 2000 x 2000 case and the stress case."""
    rng = random.Random(570)

    def part(base, steps):
        """A base string and `steps` random valid indices (each step doubles the length)."""
        indices, length = [], len(base)
        for _ in range(steps):
            indices.append(rng.randrange(length))
            length *= 2
        return base, indices

    def letters(length):
        return ''.join(rng.choice('ACGT') for _ in range(length))

    same = part('ACGT', 3)
    cases = [
        ('edge_A_vs_C', [part('A', 0), part('C', 0)]),
        ('edge_same_letter', [part('G', 0), part('G', 0)]),
        ('edge_identical', [same, same]),
        ('edge_1_vs_256', [part('G', 0), part('TACG', 6)]),
        ('edge_256_vs_1', [part('TACG', 6), part('G', 0)]),
        ('edge_all_A_vs_all_T', [part('AAAA', 4), part('TTTT', 4)]),
        ('edge_first_last_index', [('ACG', [0, 5, 11]), ('T', [0, 1, 3])]),
    ]
    for k in range(20):
        cases.append((f'random_{k:02d}', [part(letters(rng.randint(1, 8)), rng.randint(0, 5)),
                                          part(letters(rng.randint(1, 8)), rng.randint(0, 5))]))
    cases.append(('large_2000_x_2000', [part(letters(125), 4), part(letters(250), 3)]))
    tests = [('generated ' + name, write_input(name, parts), None, ('basic', 'efficient'))
             for name, parts in cases]
    tests.append(('stress 19456 x 19456', write_input('stress_19456_x_19456', [STRESS_X, STRESS_Y]),
                  STRESS_COST, ('efficient',)))
    return tests


def collect_tests():
    """(name, input file, expected cost or None, programs to run) for every test."""
    tests = []
    samples = sorted(glob.glob(os.path.join(HERE, 'SampleTestCases', 'input*.txt')))
    if not samples:
        print('Note: no SampleTestCases folder next to run_tests.py, so the samples are skipped.')
    for path in samples:
        expected_path = os.path.join(os.path.dirname(path), os.path.basename(path).replace('input', 'output'))
        expected = None
        if os.path.exists(expected_path):
            with open(expected_path) as f:
                try:
                    expected = int(f.readline())
                except ValueError:
                    pass
        tests.append(('sample ' + os.path.basename(path), path, expected, ('basic', 'efficient')))
    datapoints = glob.glob(os.path.join(HERE, 'Datapoints', 'in*.txt'))
    if not datapoints:
        print('Note: no Datapoints folder next to run_tests.py, so in1 ... in15 are skipped.')
    for path in sorted(datapoints, key=lambda p: int(re.sub(r'\D', '', os.path.basename(p)) or 0)):
        tests.append(('datapoint ' + os.path.basename(path), path, None, ('basic', 'efficient')))
    return tests + generated_tests()


def run_test(path, expected, programs):
    """Runs one test. Returns (x, y, problems, {program: (cost, time, memory)})."""
    x, y = generate(path)
    problems, results = [], {}
    for prog in programs:
        out = os.path.join(OUTPUT_DIR, prog + '_' + os.path.basename(path))
        if os.path.exists(out):
            os.remove(out)
        code, stdout, stderr = run([os.path.join(HERE, prog), path, out])
        if code is None:
            problems.append(f'{prog}: still running after {TIME_LIMIT} s, so it was stopped')
        elif code != 0 or not os.path.exists(out):
            problems.append(f'{prog}: crashed (exit code {code})')
        else:
            if stdout or stderr:
                problems.append(f'{prog}: printed to the terminal; it must only write the output file')
            cost, time_ms, memory, errors = check_output(x, y, out)
            problems += [f'{prog}: {e}' for e in errors]
            if cost is not None:
                results[prog] = (cost, time_ms, memory)
    costs = {prog: r[0] for prog, r in results.items()}
    reference = expected
    if reference is None and len(x) * len(y) <= 300000:  # the Python DP is slow beyond this
        reference = optimal_cost(x, y)
    if reference is not None:
        for prog, cost in costs.items():
            if cost != reference:
                problems.append(f'{prog}: cost {cost}, but the optimal cost is {reference}')
    elif len(set(costs.values())) > 1:
        problems.append(f"basic and efficient disagree: {costs['basic']} vs {costs['efficient']}")
    return x, y, problems, results


def check_scripts(path, expected):
    """The graders run basic.sh and efficient.sh, so run each of them once."""
    x, y = generate(path)
    checks = []
    for prog in ('basic', 'efficient'):
        label = f'{prog}.sh on {os.path.basename(path)}'
        script = os.path.join(HERE, prog + '.sh')
        if not os.path.exists(script):
            checks.append((label, None, [f'{prog}.sh was not found']))
            continue
        out = os.path.join(OUTPUT_DIR, prog + '_sh_' + os.path.basename(path))
        if os.path.exists(out):
            os.remove(out)
        code, stdout, _ = run(['bash', script, path, out])  # stderr may hold compiler warnings
        if code != 0 or not os.path.exists(out):
            reason = f'still running after {TIME_LIMIT} s' if code is None else f'exit code {code}'
            checks.append((label, None, [f'{prog}.sh failed ({reason})']))
            continue
        cost, _, _, problems = check_output(x, y, out)
        if stdout:
            problems.append('printed to the terminal; it must only write the output file')
        if expected is not None and cost is not None and cost != expected:
            problems.append(f'cost {cost}, but the expected cost is {expected}')
        checks.append((label, cost, problems))
    return checks


def main():
    compile_programs()
    os.makedirs(INPUT_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tests = collect_tests()
    width = max(len(t[0]) for t in tests) + 2
    counts = {'passed': 0, 'total': 0}

    def report(ok, text, problems):
        counts['total'] += 1
        counts['passed'] += ok
        print(('PASS  ' if ok else 'FAIL  ') + text)
        for p in problems:
            print('        - ' + p)

    print()
    first_name, first_path, first_expected, _ = tests[0]  # a sample when there are samples
    for label, cost, problems in check_scripts(first_path, first_expected):
        report(not problems, f'{label:{width}s} cost={cost}', problems)

    largest = None  # the biggest input both programs solved, for the memory check
    for name, path, expected, programs in tests:
        x, y, problems, results = run_test(path, expected, programs)
        cost = next(iter(results.values()))[0] if results else None
        line = f'{name:{width}s} m={len(x):>5d}  n={len(y):>5d}  cost={cost}'
        if programs == ('efficient',) and results:
            line += f'  ({results["efficient"][1]:.0f} ms)'
        report(not problems, line, problems)
        if len(results) == 2 and (largest is None or len(x) * len(y) > largest[0]):
            largest = (len(x) * len(y), name, results['basic'][2], results['efficient'][2])

    if largest:
        _, name, basic_memory, efficient_memory = largest
        ok = efficient_memory < basic_memory
        report(ok, f'memory on the largest input ({name}): basic {basic_memory:.0f} KB, '
                   f'efficient {efficient_memory:.0f} KB',
               [] if ok else ['the efficient version should use less memory than the basic one'])

    print(f"\n{counts['passed']} of {counts['total']} checks passed.")
    sys.exit(0 if counts['passed'] == counts['total'] else 1)


if __name__ == '__main__':
    main()
