# Basic: input generation and dynamic programming

Scope confirmed by Zhongbo Sun on 2026-12-08: Basic input generation and DP.
The baseline implementation already existed at commit `bd4d045`. This branch
adds input validation and independent regression coverage; it does not claim
that Zhongbo Sun authored all pre-existing code or change the DP recurrence.

## Input generation

For each index `k`, insert a copy of the **current** string immediately after
its zero-based position `k`:

```text
next = current[0:k+1] + current + current[k+1:]
```

For `ACTG` with indices `3, 6, 1`, the stages are:

```text
ACTG
ACTGACTG
ACTGACTACTGACTGG
ACACTGACTACTGACTGGTGACTACTGACTGG
```

Every step doubles the length. The two strings have separate index lists;
their numbers of expansion steps need not match. Each index is checked
against the current string length before expansion.

The revised Basic parser rejects unreadable or incomplete files, unsupported
DNA characters, extra base strings, malformed decimal indices, overflow and
out-of-range positions. It accepts CRLF, blank lines and whitespace around
tokens. Valid input still produces only the required output file. Invalid
input returns a nonzero status before attempting the DP.

The official handout promises valid grading input. These checks improve local
diagnostics and robustness; they are not evidence that the old DP failed
valid grading cases. The Basic size bound is 2000 in the handout, but official
sample 5 expands to 4096 per string, so no new hard 2000-character rejection
is imposed.

## DP definition and correctness

`OPT[i][j]` is the minimum alignment cost for the first `i` characters of X
and the first `j` characters of Y. The gap cost is 30. The mismatch table is
the fixed A/C/G/T table from the handout.

```text
OPT[i][0] = 30*i
OPT[0][j] = 30*j
OPT[i][j] = min(
    OPT[i-1][j-1] + mismatch(X[i-1], Y[j-1]),
    OPT[i-1][j]   + 30,
    OPT[i][j-1]   + 30
)
```

Every alignment ends in exactly one of those three cases. Removing its last
column leaves a smaller prefix problem. Taking the cheapest of all three
therefore gives the optimum by induction on prefix lengths. Traceback chooses
a predecessor realizing that value, so its columns reproduce both inputs and
have the optimal reported cost. Ties may yield different correct alignments.

For example, A versus C must cost **60**, from two gaps, rather than their
direct mismatch cost of 110. A versus G costs **48**, and identical strings
cost **0**. These are useful checks when discussing the algorithm.

The full table takes `O(m*n)` time and space; traceback takes `O(m+n)` time.
String generation is separate from the timed alignment, as in the existing
program and report.

## Validation and contribution wording

`tests/test_basic.cpp` exercises the real Basic source and compares tiny
alignments to an exhaustive enumeration of all alignment paths, rather than
another copy of the same DP. It also checks parsing and literal generation
examples. Run the commands in the root README on Linux before submission.

This session also fixes Windows shell line endings/ZIP permissions and makes
the output checker reject extra lines and invalid metrics. Those are
integration improvements, separate from Basic ownership.

Suggested wording for the team's contribution review (confirm actual team
history before placing it in the final report):

> Zhongbo Sun worked on the Basic input-generation and dynamic-programming module.
> During final review, Zhongbo Sun used OpenAI ChatGPT/Codex to add validation for
> input files and expansion indices, verify the existing DP recurrence, and
> add independent generation and optimal-alignment regression tests. This
> review also identified and fixed Windows-to-Linux packaging and output-
> validation issues. The existing algorithm implementation and benchmark
> measurements originated before this review.

Do not replace the team's other contributions or claim all work was equal
without agreement. Add actual USC IDs only to the private final report.
Update the AI acknowledgment to describe this pass accurately. The initial
Windows checks used measurement adapters. A subsequent native Linux pass
on 2026-12-08 used Ubuntu 24.04.5 and g++ 13.3.0 with the unchanged POSIX
interfaces: the full suite passed 52/52, and this module's 17 invalid-input
cases and 7,225 exhaustive alignment pairs passed both normally and under
AddressSanitizer/UndefinedBehaviorSanitizer. Windows-built and Linux-built
ZIPs also passed direct-launch tests after system unzip without chmod.
These later tests do not establish who performed the older report experiments.
