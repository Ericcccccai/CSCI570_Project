// CSCI 570 Fall 2026 Final Project - Sequence Alignment, basic version.
//
// Bottom-up dynamic programming over the full (m+1) x (n+1) table, then a
// top-down pass (backtracking) from OPT(m, n) to recover one optimal alignment.
// Time O(mn), memory O(mn).
//
// Build and run:  g++ -O2 -std=c++11 -o basic basic.cpp
//                 ./basic input.txt output.txt

#include <sys/resource.h>
#include <sys/time.h>

#include <algorithm>
#include <cctype>
#include <climits>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <stdexcept>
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
        if (indices[k] < 0 || (size_t) indices[k] >= s.size())
            throw runtime_error("insertion index is outside the current string");
        if (s.size() > s.max_size() / 2 || s.size() > (size_t) INT_MAX / 2)
            throw runtime_error("generated string is too long");
        string copy = s;
        s.insert((size_t) indices[k] + 1, copy);
    }
    return s;
}

// Input file: base string s0, its indices (one per line), base string t0, its indices.
static void readInput(const char* path, string& x, string& y) {
    ifstream in(path);
    if (!in) throw runtime_error("cannot open input file");
    vector<string> lines;
    string raw;
    while (getline(in, raw)) {
        // Trim surrounding whitespace, including CRLF, without changing tokens.
        size_t first = raw.find_first_not_of(" \t\r\n\f\v");
        if (first == string::npos) continue;
        size_t last = raw.find_last_not_of(" \t\r\n\f\v");
        lines.push_back(raw.substr(first, last - first + 1));
    }
    if (in.bad()) throw runtime_error("cannot read input file");

    string generated[2];
    size_t pos = 0;
    for (int s = 0; s < 2; s++) {
        if (pos == lines.size()) throw runtime_error("input must contain two base strings");
        string base = lines[pos++];
        if (base.find_first_not_of("ACGT") != string::npos)
            throw runtime_error("base strings must contain only A, C, G and T");
        if (base.size() > (size_t) INT_MAX)
            throw runtime_error("base string is too long");
        vector<int> indices;
        while (pos < lines.size() && lines[pos].find_first_not_of("ACGT") != string::npos) {
            const string& token = lines[pos++];
            int index = 0;
            for (size_t k = 0; k < token.size(); k++) {
                if (token[k] < '0' || token[k] > '9')
                    throw runtime_error("indices must be unsigned decimal integers");
                int digit = token[k] - '0';
                if (index > (INT_MAX - digit) / 10)
                    throw runtime_error("insertion index is too large");
                index = index * 10 + digit;
            }
            indices.push_back(index);
        }
        generated[s] = generateString(base, indices);
    }
    if (pos != lines.size()) throw runtime_error("input contains more than two base strings");
    x = generated[0];
    y = generated[1];
}

// ---------------------------------------------------------------------------
// Basic dynamic programming solution
// ---------------------------------------------------------------------------

// OPT(i, j) = minimum cost of aligning x1..xi with y1..yj
//           = min( ALPHA[xi][yj] + OPT(i-1, j-1),   // match xi with yj
//                  DELTA + OPT(i-1, j),             // xi is a gap
//                  DELTA + OPT(i, j-1) )            // yj is a gap
// with OPT(i, 0) = i * DELTA and OPT(0, j) = j * DELTA.
static Alignment basicSolution(const string& x, const string& y) {
    int m = (int) x.size();
    int n = (int) y.size();
    vector<int> xc(m), yc(n);
    for (int i = 0; i < m; i++) xc[i] = code(x[i]);
    for (int j = 0; j < n; j++) yc[j] = code(y[j]);

    // Bottom-up pass: fill the whole table.
    vector<vector<int> > opt(m + 1, vector<int>(n + 1));
    for (int i = 0; i <= m; i++) opt[i][0] = i * DELTA;
    for (int j = 0; j <= n; j++) opt[0][j] = j * DELTA;
    for (int i = 1; i <= m; i++) {
        const int* mismatch = ALPHA[xc[i - 1]];
        for (int j = 1; j <= n; j++) {
            int best = opt[i - 1][j - 1] + mismatch[yc[j - 1]];
            int xGap = opt[i - 1][j] + DELTA;
            if (xGap < best) best = xGap;
            int yGap = opt[i][j - 1] + DELTA;
            if (yGap < best) best = yGap;
            opt[i][j] = best;
        }
    }

    // Top-down pass: walk back from OPT(m, n) to recover the alignment.
    string first, second;
    first.reserve(m + n);
    second.reserve(m + n);
    int i = m, j = n;
    while (i > 0 || j > 0) {
        if (i > 0 && j > 0 && opt[i][j] == opt[i - 1][j - 1] + ALPHA[xc[i - 1]][yc[j - 1]]) {
            first += x[i - 1];
            second += y[j - 1];
            i--;
            j--;
        } else if (i > 0 && opt[i][j] == opt[i - 1][j] + DELTA) {
            first += x[i - 1];
            second += '_';
            i--;
        } else {
            first += '_';
            second += y[j - 1];
            j--;
        }
    }
    reverse(first.begin(), first.end());
    reverse(second.begin(), second.end());

    Alignment result;
    result.cost = opt[m][n];
    result.first = first;
    result.second = second;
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
    try {
        readInput(argv[1], x, y);
    } catch (const exception& error) {
        fprintf(stderr, "Invalid input: %s\n", error.what());
        return 1;
    }

    struct timeval begin, end;
    gettimeofday(&begin, 0);

    Alignment alignment = basicSolution(x, y);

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
