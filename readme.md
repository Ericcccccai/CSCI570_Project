# CSCI 570 — Sequence Alignment

The submission implementation is **C++11**. Use the files at the repository root:
`basic.cpp` uses full-table dynamic programming with traceback, and
`efficient.cpp` uses linear-space DP and divide and conquer to recover an
optimal alignment. The nested Java files are an older implementation, not
part of the C++ submission.

## Run on Linux

```sh
./basic.sh SampleTestCases/input1.txt basic-output.txt
./efficient.sh SampleTestCases/input1.txt efficient-output.txt
python3 run_tests.py
```

Each output file contains exactly five lines: optimal cost, first alignment,
second alignment, runtime in milliseconds, and peak resident memory in KB.
Gaps are underscores. Distinct alignments can have the same optimal cost.
The sample above has cost 1296. The launchers require Bash and g++ and stop
if compilation fails. The test runner requires Python 3 and is not submitted.

## Basic input and DP checks

The `sunny/basic-input-dp` branch adds validation and regression coverage for
Zhongbo Sun's assigned Basic input generation and DP scope. See
[Basic notes](docs/BASIC_NOTES.md) for the recurrence, generation examples,
actual changes, and validation limits.

From the repository root on Linux:

```sh
mkdir -p test_files
g++ -O2 -std=c++11 -Wall -Wextra -pedantic tests/test_basic.cpp -o test_files/test_basic
./test_files/test_basic test_files
python3 -B -m unittest discover -s tests -p 'test_*.py' -v
python3 run_tests.py
```

The Python unit tests can also run on Windows. The C++ programs use the
course's POSIX timing/memory APIs and require a Linux environment for final
verification. Windows logic tests with timing/memory adapters do not validate
the Linux launchers or the report's benchmark values. Do not include `tests/`
or `docs/` in the submission archive.

### Verified Linux environment (2026-12-08)

The current Basic and packaging changes were tested natively on WSL 2,
Ubuntu 24.04.5, g++ 13.3.0 and Python 3.12.3 as a non-root user. The complete
`run_tests.py` suite passed 52/52 checks, including the 19456-by-19456 stress
case. Basic's 17 invalid-input cases and 7,225 exhaustive alignment pairs
passed both normally and with AddressSanitizer/UndefinedBehaviorSanitizer.
The 10 Python regressions passed as well.

To enter the installed environment from Windows, run
`wsl -d CSCI570-Ubuntu`. The verified source snapshot is at
`/opt/csci570/validation-_z2rjjq4/CSCI570_Project`; it is separate from the
Windows Git working copy. Re-copy/retest after any later source changes.

Both Windows-built and Linux-built ZIPs passed extraction and direct launcher
execution with system `unzip`, without repairing permissions, using an
unrelated working directory and external paths containing spaces. To verify
a newly built archive on Linux:

```sh
python3 tests/verify_package_linux.py --repo . \
    --archive /private/path/TEAM_IDS.zip \
    --report /private/path/Summary.pdf \
    --output-json /private/path/package-validation.json
```

Replace `TEAM_IDS.zip` with the actual team-ID filename. This checks package
contents and execution, not the accuracy of member IDs or report text. The
2026-12-08 packaging run used test IDs and a report draft, so it was a
technical rehearsal, not a final Gradescope submission.

## Final report and archive

- The root [Summary.pdf](Summary.pdf) is the C++ report draft, with the existing
  15-datapoint Linux benchmark, memory and time plots, analysis, threshold
  justification and AI acknowledgment. Use [Summary.docx](Summary.docx) to
  replace the USC ID and contribution placeholders on a private copy, review
  the report as a team, then export that copy as `Summary.pdf`. Do not commit
  member IDs or the completed archive to this public repository.
- Prepare the archive locally (replace the example IDs with all team members'
  actual USC IDs; select the private reviewed PDF, not the root draft):

  ```sh
  python3 make_submission.py --report /private/path/Summary.pdf \
      1000000001 1000000002 1000000003 1000000004 1000000005
  ```

- Extract the archive into a clean directory on Linux and run both launchers
  on the sample using paths outside the archive. Check both costs and all
  five output lines. The ZIP includes only the two C++ sources, both launchers,
  and the report, inside the team-ID directory.
- The packager normalizes shell scripts to LF and stores Unix executable
  permissions, including when run from Windows. It does not inspect the
  report's member-ID/contribution placeholders; review the PDF itself first.
- One team member uploads the ZIP to the Final Project assignment on
  Gradescope, then adds and verifies all teammates under Group Members.
