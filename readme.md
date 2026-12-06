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
- One team member uploads the ZIP to the Final Project assignment on
  Gradescope, then adds and verifies all teammates under Group Members.
