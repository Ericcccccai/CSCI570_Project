#!/usr/bin/env python3
"""Verify a local submission ZIP on Linux without repairing its permissions.

This is a technical packaging dry run. Passing does not certify that student
IDs or report contribution fields are ready for submission.
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile


FILES = {"basic.cpp", "efficient.cpp", "basic.sh", "efficient.sh", "Summary.pdf"}
BASES = "ACGT"
MISMATCH = ((0, 110, 48, 94), (110, 0, 118, 48),
            (48, 118, 0, 110), (94, 48, 110, 0))


def require(condition, description):
    if not condition:
        raise AssertionError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def execute(command, cwd, timeout=120):
    process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, text=True,
                               start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise AssertionError(f"timed out after {timeout}s: {command[0]}")
    return process.returncode, stdout, stderr


def expand_input(path):
    """Independent interpretation of the course's valid sample input format."""
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
             if line.strip()]
    strings = []
    index = 0
    for _ in range(2):
        require(index < len(lines), "sample missing base string")
        sequence = lines[index]
        index += 1
        require(all(letter in BASES for letter in sequence), "invalid sample DNA")
        while index < len(lines) and lines[index].isdigit():
            position = int(lines[index])
            index += 1
            require(0 <= position < len(sequence), "invalid sample insertion index")
            sequence = sequence[:position + 1] + sequence + sequence[position + 1:]
        strings.append(sequence)
    require(index == len(lines), "sample has unconsumed lines")
    return strings


def inspect_output(path, first, second, expected):
    require(path.is_file(), f"output was not created: {path.name}")
    lines = path.read_text(encoding="utf-8").splitlines()
    require(len(lines) == 5, f"expected exactly 5 lines, got {len(lines)}")
    require(re.fullmatch(r"[0-9]+", lines[0]) is not None, "cost is not an integer")
    cost = int(lines[0])
    require(cost == expected, f"cost {cost} != official expected cost {expected}")
    a, b = lines[1:3]
    require(len(a) == len(b), "alignment lengths differ")
    require(all(letter in "ACGT_" for letter in a + b), "invalid alignment character")
    require(a.replace("_", "") == first, "alignment changes the first sequence")
    require(b.replace("_", "") == second, "alignment changes the second sequence")
    actual = 0
    for left, right in zip(a, b):
        require(left != "_" or right != "_", "double-gap column")
        actual += 30 if "_" in (left, right) else MISMATCH[BASES.index(left)][BASES.index(right)]
    require(actual == cost, "alignment and reported costs disagree")
    elapsed, memory = float(lines[3]), float(lines[4])
    require(math.isfinite(elapsed) and elapsed >= 0, "invalid elapsed time")
    require(math.isfinite(memory) and memory > 0, "invalid peak RSS")
    return {"cost": cost, "m": len(first), "n": len(second),
            "time_ms": elapsed, "memory_kb": memory, "output_lines": len(lines)}


def verify(args, result):
    require(sys.platform.startswith("linux"), "Run this verifier on Linux")
    require(shutil.which("unzip") is not None, "System unzip is required")
    require(shutil.which("g++") is not None, "g++ is required")
    repo, archive_path = args.repo.resolve(), args.archive.resolve()
    report = (args.report or repo / "Summary.pdf").resolve()
    team = archive_path.stem
    ids = team.split("_")
    require(4 <= len(ids) <= 6 and len(set(ids)) == len(ids), "ZIP must name 4-6 distinct team IDs")
    require(all(re.fullmatch(r"[0-9]{10}", value) for value in ids), "ZIP IDs must be 10 digits")
    require(archive_path.suffix == ".zip", "Archive extension must be .zip")
    result.update({"archive": str(archive_path), "archive_sha256": sha256(archive_path.read_bytes()),
                   "report_sha256": sha256(report.read_bytes()),
                   "platform": platform.platform(), "members": [], "sample_runs": [],
                   "negative_runs": [], "source_independence": "only five ZIP files extracted into a temporary Linux directory"})
    with ZipFile(archive_path) as archive:
        entries = archive.infolist()
        expected_names = {f"{team}/{name}" for name in FILES}
        require(len(entries) == 5, f"ZIP has {len(entries)} entries, expected 5")
        require({item.filename for item in entries} == expected_names,
                "ZIP contains duplicate, missing, unexpected or misnested files")
        require(archive.testzip() is None, "ZIP CRC validation failed")
        for name in sorted(FILES):
            item = archive.getinfo(f"{team}/{name}")
            data = archive.read(item)
            mode = item.external_attr >> 16
            require(item.create_system == 3, f"{name}: ZIP lacks Unix mode metadata")
            require(stat.S_ISREG(mode), f"{name}: ZIP member is not a regular file")
            require(stat.S_IMODE(mode) == (0o755 if name.endswith(".sh") else 0o644),
                    f"{name}: unexpected permissions {oct(stat.S_IMODE(mode))}")
            source = report if name == "Summary.pdf" else repo / name
            expected_bytes = source.read_bytes()
            if name.endswith(".sh"):
                expected_bytes = expected_bytes.replace(b"\r\n", b"\n")
                require(b"\r" not in data, f"{name}: contains CR characters")
                require(data.startswith(b"#!/bin/bash\n"), f"{name}: invalid LF shebang")
            require(sha256(data) == sha256(expected_bytes), f"{name}: source bytes changed while packaging")
            result["members"].append({"name": name, "sha256": sha256(data),
                                      "unix_mode": oct(stat.S_IMODE(mode)), "bytes": len(data)})

    with tempfile.TemporaryDirectory(prefix="csci570-package-linux-") as folder:
        workspace = Path(folder)
        extracted = workspace / "extracted archive"
        external = workspace / "external inputs and outputs"
        unrelated_cwd = workspace / "unrelated working directory"
        external.mkdir()
        unrelated_cwd.mkdir()
        code, stdout, stderr = execute(["unzip", "-q", str(archive_path), "-d", str(extracted)],
                                      cwd=unrelated_cwd)
        require(code == 0, f"unzip failed: {stderr}")
        package = extracted / team
        require({path.name for path in package.iterdir()} == FILES, "Unexpected files after unzip")
        for program in ("basic", "efficient"):
            launcher = package / f"{program}.sh"
            require(stat.S_IMODE(launcher.stat().st_mode) == 0o755,
                    f"{program}: unzip did not preserve executable permissions")
            require(os.access(launcher, os.X_OK), f"{program}: not executable after unzip")
            for number in range(1, 6):
                sample = repo / "SampleTestCases" / f"input{number}.txt"
                expected_file = repo / "SampleTestCases" / f"output{number}.txt"
                expected = int(expected_file.read_text().splitlines()[0])
                source = external / f"official sample {number}.txt"
                shutil.copyfile(sample, source)
                output = external / f"{program} output {number}.txt"
                first, second = expand_input(source)
                # Direct launch: no bash prefix and no chmod, from outside the ZIP directory.
                code, stdout, stderr = execute([str(launcher), str(source), str(output)],
                                              cwd=unrelated_cwd)
                require(code == 0, f"{program} sample {number} exit={code}: {stderr}")
                require(stdout == "" and stderr == "", f"{program} sample {number}: unexpected terminal output")
                run = {"program": program, "sample": number, "exit_code": code,
                       "stdout_empty": True, "stderr_empty": True,
                       **inspect_output(output, first, second, expected)}
                result["sample_runs"].append(run)
                print(f"PASS {program}.sh sample {number}: cost={run['cost']}, lines=5", flush=True)

            missing = external / "input does not exist.txt"
            bad_output = external / f"{program} missing input output.txt"
            code, stdout, stderr = execute([str(launcher), str(missing), str(bad_output)],
                                          cwd=unrelated_cwd)
            require(code != 0 and not bad_output.exists(), f"{program}: missing input was not safely rejected")
            require(stdout == "", f"{program}: missing-input failure printed stdout")
            result["negative_runs"].append({"program": program, "case": "missing input path",
                                            "exit_code": code, "created_output": False})
            code, stdout, stderr = execute([str(launcher)], cwd=unrelated_cwd)
            require(code != 0 and stdout == "", f"{program}: missing arguments were not safely rejected")
            result["negative_runs"].append({"program": program, "case": "missing arguments",
                                            "exit_code": code})
            print(f"PASS {program}.sh missing-input and missing-argument rejection", flush=True)

        # Neither launcher is allowed to fall back to sources in the original repository.
        require({path.name for path in package.iterdir()} == FILES | {"basic", "efficient"},
                "Launchers created unexpected files beside the five submission files")
    result["passed"] = True
    result["summary"] = "5 ZIP members, 10 Linux sample launches, 4 invalid-invocation checks passed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--report", type=Path,
                        help="Expected report bytes; defaults to repo/Summary.pdf for the draft-based dry run")
    args = parser.parse_args()
    result = {"passed": False,
              "scope": "Technical packaging test only; IDs and report contributions require separate review"}
    try:
        verify(args, result)
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"
        print("FAIL " + result["error"], file=sys.stderr, flush=True)
    finally:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if result["passed"]:
        print("PASS " + result["summary"], flush=True)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
