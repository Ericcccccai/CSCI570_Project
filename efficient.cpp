// CSCI 570 Fall 2026 Final Project - Sequence Alignment, memory-efficient version.
//
// Divide and conquer + dynamic programming (as in the lecture slides):
//   1. Split X in half: X_L and X_R.
//   2. With a DP that keeps only two rows, compute
//        prefix[k] = OPT(X_L, y1..yk)        for every k = 0..n   (forward pass)
//        suffix[k] = OPT(X_R, y(k+1)..yn)    for every k = 0..n   (backward pass)
//   3. The optimal split point of Y is the k that minimizes prefix[k] + suffix[k].
//   4. Recursively align (X_L, y1..yk) and (X_R, y(k+1)..yn) and concatenate.
// Small subproblems are solved directly with the basic DP (see THRESHOLD).
// Time O(mn), memory O(m + n).
//
// Build and run:  g++ -O2 -std=c++11 -o efficient efficient.cpp
//                 ./efficient input.txt output.txt

#include <sys/resource.h>
#include <sys/time.h>

#include <algorithm>
#include <cctype>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <string>
#include <vector>

using namespace std;

// Gap penalty and mismatch costs are fixed by the project description.
static const int DELTA = 30;
static const int ALPHA[4][4] = {
    //  A    C    G    T
    {   0, 110,  48,  94 },  // A
    { 110,   0, 118,  48 },  // C
    {  48, 118,   0, 110 },  // G
    {  94,  48, 110,   0 }   // T
};

// Base-case threshold: a subproblem of size m' + n' <= THRESHOLD (or one in
// which a string has length 1) is solved directly with the basic DP instead of
// being split further. See Summary.pdf for how it was chosen.
static const int THRESHOLD = 64;

// The two input strings, and the same strings as codes 0..3 (A, C, G, T).
static string X, Y;
static vector<int> xc, yc;

// Reusable O(n) rows for the forward and backward passes.
static vector<int> forwardA, forwardB, backwardA, backwardB;

// Reusable buffers for the base-case basic DP and its backtracking.
static vector<int> baseTable;
static vector<char> traceFirst, traceSecond;

// The alignment is built left to right while the recursion runs.
static string outFirst, outSecond;

// Maps A, C, G, T to 0, 1, 2, 3 (the row/column order of ALPHA).
static int code(char c) {
    switch (c) {
        case 'A': return 0;
        case 'C': return 1;
        case 'G': return 2;
        default:  return 3;  // 'T'
    }
}

struct Alignment {
    int cost;
    string first;
    string second;
};

// ---------------------------------------------------------------------------
// Input string generator (Part I-B of the project description)
// ---------------------------------------------------------------------------

// Each index n means: insert a copy of the current string into itself right
// after index n (0-indexed). Every step doubles the length.
static string generateString(const string& base, const vector<int>& indices) {
    string s = base;
    for (size_t k = 0; k < indices.size(); k++) {
        string copy = s;
        s.insert(indices[k] + 1, copy);
    }
    return s;
}

// Input file: base string s0, its indices (one per line), base string t0, its indices.
static void readInput(const char* path, string& x, string& y) {
    ifstream in(path);
    vector<string> lines;
    string raw;
    while (getline(in, raw)) {
        string line;  // keep only letters and digits; this also drops \r (Windows line endings)
        for (size_t k = 0; k < raw.size(); k++) {
            unsigned char c = raw[k];
            if (isalnum(c)) line += (char) toupper(c);
        }
        if (!line.empty()) lines.push_back(line);
    }

    string generated[2];
    size_t pos = 0;
    for (int s = 0; s < 2; s++) {
        string base = lines[pos++];
        vector<int> indices;
        while (pos < lines.size() && isdigit((unsigned char) lines[pos][0])) {
            indices.push_back(atoi(lines[pos++].c_str()));
        }
        generated[s] = generateString(base, indices);
    }
    x = generated[0];
    y = generated[1];
}

// ---------------------------------------------------------------------------
// Memory-efficient solution
// ---------------------------------------------------------------------------

// Forward pass with two rows. Returns row r where
// r[k] = OPT(x[xLo..xHi), y[yLo..yLo+k)) for k = 0..n.
static const int* forwardCosts(int xLo, int xHi, int yLo, int yHi) {
    int n = yHi - yLo;
    int* prev = forwardA.data();
    int* cur = forwardB.data();
    for (int k = 0; k <= n; k++) prev[k] = k * DELTA;
    for (int i = xLo; i < xHi; i++) {
        const int* mismatch = ALPHA[xc[i]];
        cur[0] = prev[0] + DELTA;
        for (int k = 1; k <= n; k++) {
            int best = prev[k - 1] + mismatch[yc[yLo + k - 1]];
            int xGap = prev[k] + DELTA;
            if (xGap < best) best = xGap;
            int yGap = cur[k - 1] + DELTA;
            if (yGap < best) best = yGap;
            cur[k] = best;
        }
        swap(prev, cur);
    }
    return prev;
}

// Backward pass with two rows, running from the ends of both strings.
// Returns row r where r[k] = OPT(x[xLo..xHi), y[yLo+k..yHi)) for k = 0..n,
// so it is indexed the same way as the forward row.
static const int* backwardCosts(int xLo, int xHi, int yLo, int yHi) {
    int n = yHi - yLo;
    int* prev = backwardA.data();
    int* cur = backwardB.data();
    for (int k = 0; k <= n; k++) prev[k] = (n - k) * DELTA;
    for (int i = xHi - 1; i >= xLo; i--) {
        const int* mismatch = ALPHA[xc[i]];
        cur[n] = prev[n] + DELTA;
        for (int k = n - 1; k >= 0; k--) {
            int best = prev[k + 1] + mismatch[yc[yLo + k]];
            int xGap = prev[k] + DELTA;
            if (xGap < best) best = xGap;
            int yGap = cur[k + 1] + DELTA;
            if (yGap < best) best = yGap;
            cur[k] = best;
        }
        swap(prev, cur);
    }
    return prev;
}

// Base case: basic DP (full table) on x[xLo..xHi) and y[yLo..yHi), then backtrack.
static void basicAlign(int xLo, int xHi, int yLo, int yHi) {
    int m = xHi - xLo;
    int n = yHi - yLo;
    int width = n + 1;
    int* opt = baseTable.data();  // preallocated in efficientSolution, always large enough

    for (int k = 0; k <= n; k++) opt[k] = k * DELTA;
    for (int i = 1; i <= m; i++) {
        int row = i * width;
        int prevRow = row - width;
        opt[row] = i * DELTA;
        const int* mismatch = ALPHA[xc[xLo + i - 1]];
        for (int k = 1; k <= n; k++) {
            int best = opt[prevRow + k - 1] + mismatch[yc[yLo + k - 1]];
            int xGap = opt[prevRow + k] + DELTA;
            if (xGap < best) best = xGap;
            int yGap = opt[row + k - 1] + DELTA;
            if (yGap < best) best = yGap;
            opt[row + k] = best;
        }
    }

    // Backtrack from the bottom-right corner (this produces the alignment reversed).
    int len = 0;
    int i = m, k = n;
    while (i > 0 || k > 0) {
        int here = opt[i * width + k];
        if (i > 0 && k > 0 &&
            here == opt[(i - 1) * width + (k - 1)] + ALPHA[xc[xLo + i - 1]][yc[yLo + k - 1]]) {
            traceFirst[len] = X[xLo + i - 1];
            traceSecond[len] = Y[yLo + k - 1];
            i--;
            k--;
        } else if (i > 0 && here == opt[(i - 1) * width + k] + DELTA) {
            traceFirst[len] = X[xLo + i - 1];
            traceSecond[len] = '_';
            i--;
        } else {
            traceFirst[len] = '_';
            traceSecond[len] = Y[yLo + k - 1];
            k--;
        }
        len++;
    }
    for (int p = len - 1; p >= 0; p--) {
        outFirst += traceFirst[p];
        outSecond += traceSecond[p];
    }
}

// Appends an optimal alignment of x[xLo..xHi) and y[yLo..yHi) to the output.
static void divideAndConquer(int xLo, int xHi, int yLo, int yHi) {
    int m = xHi - xLo;
    int n = yHi - yLo;

    if (m == 0) {  // only Y left: every y character faces a gap
        for (int j = yLo; j < yHi; j++) {
            outFirst += '_';
            outSecond += Y[j];
        }
        return;
    }
    if (n == 0) {  // only X left: every x character faces a gap
        for (int i = xLo; i < xHi; i++) {
            outFirst += X[i];
            outSecond += '_';
        }
        return;
    }
    if (m + n <= THRESHOLD || m == 1 || n == 1) {
        basicAlign(xLo, xHi, yLo, yHi);  // small enough: solve directly
        return;
    }

    // Divide: split X in half and find the best place to split Y.
    int xMid = xLo + m / 2;
    const int* prefix = forwardCosts(xLo, xMid, yLo, yHi);
    const int* suffix = backwardCosts(xMid, xHi, yLo, yHi);

    int bestK = 0;
    int bestCost = INT_MAX;
    for (int k = 0; k <= n; k++) {
        int total = prefix[k] + suffix[k];
        if (total < bestCost) {
            bestCost = total;
            bestK = k;
        }
    }

    // Conquer: the two halves are independent; the left one is appended first.
    int yMid = yLo + bestK;
    divideAndConquer(xLo, xMid, yLo, yMid);
    divideAndConquer(xMid, xHi, yMid, yHi);
}

// Cost of a finished alignment: DELTA per gap, ALPHA per matched pair.
static int alignmentCost(const string& first, const string& second) {
    int cost = 0;
    for (size_t p = 0; p < first.size(); p++) {
        if (first[p] == '_' || second[p] == '_') {
            cost += DELTA;
        } else {
            cost += ALPHA[code(first[p])][code(second[p])];
        }
    }
    return cost;
}

static Alignment efficientSolution(const string& x, const string& y) {
    int m = (int) x.size();
    int n = (int) y.size();
    X = x;
    Y = y;
    xc.assign(m, 0);
    yc.assign(n, 0);
    for (int i = 0; i < m; i++) xc[i] = code(x[i]);
    for (int j = 0; j < n; j++) yc[j] = code(y[j]);

    forwardA.assign(n + 1, 0);
    forwardB.assign(n + 1, 0);
    backwardA.assign(n + 1, 0);
    backwardB.assign(n + 1, 0);
    traceFirst.assign(m + n, 0);
    traceSecond.assign(m + n, 0);
    outFirst.clear();
    outSecond.clear();
    outFirst.reserve(m + n);
    outSecond.reserve(m + n);

    // One table, allocated once, big enough for every base case:
    // m' + n' <= THRESHOLD needs at most (ceil(THRESHOLD/2) + 1)^2 cells, and a
    // subproblem with a string of length 1 needs at most 2 * (max(m, n) + 1).
    long long half = (THRESHOLD + 1) / 2 + 1;
    long long cells = max(half * half, 2LL * (max(m, n) + 1));
    cells = min(cells, (long long) (m + 1) * (n + 1));
    baseTable.assign((size_t) cells, 0);

    divideAndConquer(0, m, 0, n);

    Alignment result;
    result.first = outFirst;
    result.second = outSecond;
    result.cost = alignmentCost(result.first, result.second);
    return result;
}

// ---------------------------------------------------------------------------
// Memory and time (sample code from the project description)
// ---------------------------------------------------------------------------

// Peak memory used by the program so far, in KB.
// ru_maxrss is in KB on Linux (where grading happens) but in bytes on macOS.
static long getTotalMemory() {
    struct rusage usage;
    if (getrusage(RUSAGE_SELF, &usage) != 0) return -1;
#ifdef __APPLE__
    return usage.ru_maxrss / 1024;
#else
    return usage.ru_maxrss;
#endif
}

int main(int argc, char* argv[]) {
    if (argc < 3) return 1;
    string x, y;
    readInput(argv[1], x, y);

    struct timeval begin, end;
    gettimeofday(&begin, 0);

    Alignment alignment = efficientSolution(x, y);

    // Called only after the solution, so it reports the peak memory of the run.
    double totalMemory = getTotalMemory();
    gettimeofday(&end, 0);
    long seconds = end.tv_sec - begin.tv_sec;
    long microseconds = end.tv_usec - begin.tv_usec;
    double totalTime = seconds * 1000 + microseconds * 1e-3;

    FILE* out = fopen(argv[2], "w");
    if (out == NULL) return 1;
    fprintf(out, "%d\n%s\n%s\n%f\n%f\n", alignment.cost, alignment.first.c_str(),
            alignment.second.c_str(), totalTime, totalMemory);
    fclose(out);
    return 0;
}
