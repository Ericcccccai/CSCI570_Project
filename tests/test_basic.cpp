// Linux: g++ -O2 -std=c++11 tests/test_basic.cpp -o /tmp/test_basic
//        mkdir -p /tmp/csci570-basic-tests && /tmp/test_basic /tmp/csci570-basic-tests
// Uses the real implementation without adding test hooks to submitted code.
#define main basicProgramMain
#include "../basic.cpp"
#undef main

#include <iostream>
#include <stdexcept>

static void require(bool condition, const string& message) {
    if (!condition) throw runtime_error(message);
}

static void writeFixture(const string& path, const string& contents) {
    ofstream file(path.c_str(), ios::binary);
    require(bool(file), "cannot write test fixture");
    file << contents;
}

// These cases catch accepting corrupt input as DNA or as a different index.
static void rejectsInput(const string& path, const string& contents, const string& label) {
    writeFixture(path, contents);
    string x, y;
    bool rejected = false;
    try { readInput(path.c_str(), x, y); }
    catch (const exception&) { rejected = true; }
    require(rejected, "parser accepted " + label);
}

// Independent, literal scoring table. No production scoring helpers are used.
static int penalty(char a, char b) {
    const string bases = "ACGT";
    const int scores[4][4] = {
        {0, 110, 48, 94}, {110, 0, 118, 48},
        {48, 118, 0, 110}, {94, 48, 110, 0}
    };
    return scores[bases.find(a)][bases.find(b)];
}

// Enumerates every possible alignment of tiny strings, without a DP table.
static int exhaustiveCost(const string& a, const string& b, size_t i = 0, size_t j = 0) {
    if (i == a.size()) return int(b.size() - j) * 30;
    if (j == b.size()) return int(a.size() - i) * 30;
    return min(penalty(a[i], b[j]) + exhaustiveCost(a, b, i + 1, j + 1),
               min(30 + exhaustiveCost(a, b, i + 1, j),
                   30 + exhaustiveCost(a, b, i, j + 1)));
}

static void validateAlignment(const string& x, const string& y, const Alignment& result) {
    require(result.first.size() == result.second.size(), "alignment lengths differ");
    string recoveredX, recoveredY;
    int score = 0;
    for (size_t i = 0; i < result.first.size(); ++i) {
        char a = result.first[i], b = result.second[i];
        require(a != '_' || b != '_', "double-gap column");
        require(a == '_' || string("ACGT").find(a) != string::npos, "invalid first symbol");
        require(b == '_' || string("ACGT").find(b) != string::npos, "invalid second symbol");
        if (a != '_') recoveredX += a;
        if (b != '_') recoveredY += b;
        score += a == '_' || b == '_' ? 30 : penalty(a, b);
    }
    require(recoveredX == x && recoveredY == y, "traceback changed input strings");
    require(score == result.cost, "reported and alignment costs differ");
    require(score == exhaustiveCost(x, y), "DP did not find optimal cost");
}

int main(int argc, char* argv[]) {
    if (argc != 2) {
        cerr << "Usage: test_basic EXISTING_TEMP_DIRECTORY\n";
        return 2;
    }
    const string path = string(argv[1]) + "/basic-test-input.txt";
    try {
        // The first test fails on the original parser without depending on a crash.
        rejectsInput(path, "ACGN\nACGT\n", "a non-ACGT base");
        rejectsInput(path, "ACGT\n-1\nACGT\n", "a negative index");
        rejectsInput(path, "ACGT\n1.0\nACGT\n", "a fractional index");
        rejectsInput(path, "ACGT\n1x\nACGT\n", "an alphanumeric index");
        rejectsInput(path, "ACGT\n+1\nACGT\n", "a signed index");
        rejectsInput(path, "ACGT\n0x1\nACGT\n", "a hexadecimal index");
        rejectsInput(path, "ACGT\n2147483648\nACGT\n", "an overflowing index");
        rejectsInput(path, "ACGT\n9999999999999999999999999999999999\nACGT\n", "a huge index");
        rejectsInput(path, "ACGT\n4\nACGT\n", "an index equal to the current length");
        rejectsInput(path, "AC GT\nACGT\n", "embedded whitespace");
        rejectsInput(path, "AC-GT\nACGT\n", "punctuation in a base");
        rejectsInput(path, "ACGT\nACGT\nA\n", "a third base string");
        rejectsInput(path, "", "an empty file");
        rejectsInput(path, " \r\n\t\n", "a whitespace-only file");
        rejectsInput(path, "ACGT\n0\n", "a missing second string");
        rejectsInput(path, "0\nACGT\n", "an index before the first base");
        remove(path.c_str());
        bool missingRejected = false;
        string x, y;
        try { readInput(path.c_str(), x, y); }
        catch (const exception&) { missingRejected = true; }
        require(missingRejected, "parser accepted a missing file");

        writeFixture(path, " \r\n\t ACG \t\r\n0\r\n5\r\n\r\n T \r\n0\r\n");
        readInput(path.c_str(), x, y);
        require(x == "AACGCGAACGCG" && y == "TT", "CRLF/blank-line expansion is incorrect");
        require(generateString("ACG", vector<int>(1, 0)) == "AACGCG", "first-index insertion is incorrect");
        require(generateString("ACG", vector<int>(1, 2)) == "ACGACG", "last-index insertion is incorrect");

        vector<string> sequences(1, "");
        vector<string> level(1, "");
        for (int length = 1; length <= 3; ++length) {
            vector<string> next;
            for (size_t i = 0; i < level.size(); ++i)
                for (size_t j = 0; j < 4; ++j) next.push_back(level[i] + "ACGT"[j]);
            sequences.insert(sequences.end(), next.begin(), next.end());
            level.swap(next);
        }
        size_t checked = 0;
        for (size_t i = 0; i < sequences.size(); ++i)
            for (size_t j = 0; j < sequences.size(); ++j) {
                validateAlignment(sequences[i], sequences[j], basicSolution(sequences[i], sequences[j]));
                ++checked;
            }
        remove(path.c_str());
        cout << "PASS: 17 invalid-input cases, valid expansion fixtures, and "
             << checked << " exhaustive DP/traceback pairs\n";
        return 0;
    } catch (const exception& error) {
        remove(path.c_str());
        cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
