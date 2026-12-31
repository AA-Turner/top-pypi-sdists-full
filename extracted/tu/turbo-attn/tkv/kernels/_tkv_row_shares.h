// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
//
// What a number of a step's launches is at any row count, learned from its values at a few
// (_tkv_bound_adapter.h). It may be linear in the rows, or a share: `each` blocks for every started
// q / p rows, a block holding at most kMostRows of them, and beside a share that the launch counts in
// an argument, a second one.
//
// The contract: a formula is learned only once no other of these fits the values seen and gives
// another at any count of the span. Until then `ask` names the count that tells most of them apart.
// A formula that fits by chance launches a block too few somewhere, and leaves rows unwritten with no
// error. Plain C++: no torch, no CUDA.
#pragma once

#include <algorithm>
#include <cstdint>
#include <numeric>
#include <vector>

namespace tkv_rows {

constexpr int64_t kMostRows = 128;
// Numbers above this are addresses, never counts of blocks.
constexpr int64_t kMostBlocks = int64_t(1) << 26;
// Formulas compared at every count of a span. More than these are cut down by another count first.
constexpr size_t kMostFormulas = 20000;

struct Share {
    int64_t each = 0, p = 0, q = 1;
    int64_t at(int64_t n) const { return each * ((n * p + q - 1) / q); }
};

struct Formula {
    bool linear = false;
    int64_t base = 0, per = 0;
    Share first, more;  // of no share when `linear`
    int64_t at(int64_t n) const { return linear ? base + n * per : first.at(n) + more.at(n); }
    int64_t rows() const { return linear ? 1 : std::max(first.q, more.q); }
};

struct Learned {
    bool fits = false;
    int64_t ask = 0;  // another count to look at before `formula` holds; 0: it holds
    Formula formula;
};

using Counts = std::vector<int64_t>;

// Every share through the values, behind `first`. False: too many to list.
inline bool shares_through(const Counts& counts, const Counts& values, const Share& first,
                           std::vector<Formula>& out)
{
    Counts left(values);
    int64_t common = 0;
    for (size_t i = 0; i < counts.size(); ++i) {
        left[i] -= first.at(counts[i]);
        if (left[i] < 0 || left[i] > kMostBlocks) return true;
        common = std::gcd(common, left[i]);
    }
    if (common == 0) {
        if (first.each > 0) out.push_back({false, 0, 0, first, {}});
        return true;
    }
    Counts divisors;
    for (int64_t d = 1; d * d <= common; ++d)
        if (common % d == 0) {
            divisors.push_back(d);
            if (d * d != common) divisors.push_back(common / d);
        }
    for (int64_t each : divisors) {
        // Each count bounds the slope: (g - 1) / n < p / q <= g / n.
        int64_t lp = 0, lq = 1, hp = 1, hq = 0;
        for (size_t i = 0; i < counts.size(); ++i) {
            const int64_t g = left[i] / each, n = counts[i];
            if ((g - 1) * lq > lp * n) lp = g - 1, lq = n;
            if (g * hq < hp * n) hp = g, hq = n;
        }
        if (lp * hq >= hp * lq) continue;
        for (int64_t q = 1; q <= kMostRows; ++q)
            for (int64_t p = lp * q / lq + 1; p * hq <= hp * q; ++p) {
                if (std::gcd(p, q) != 1) continue;
                if (out.size() >= kMostFormulas) return false;
                const Share share{each, p, q};
                out.push_back(first.each > 0 ? Formula{false, 0, 0, first, share}
                                             : Formula{false, 0, 0, share, {}});
            }
    }
    return true;
}

// `values` at `counts`, which rise and start and end the span. `firsts`: shares the launch states.
inline Learned learn(const Counts& counts, const Counts& values, const std::vector<Share>& firsts,
                     bool may_be_linear)
{
    const int64_t lo = counts.front(), hi = counts.back();
    std::vector<Formula> fit;
    if (may_be_linear && hi > lo && (values.back() - values.front()) % (hi - lo) == 0) {
        Formula f;
        f.linear = true, f.per = (values.back() - values.front()) / (hi - lo);
        f.base = values.front() - lo * f.per;
        bool all = true;
        for (size_t i = 0; i < counts.size(); ++i) all &= f.at(counts[i]) == values[i];
        if (all) fit.push_back(f);
    }
    bool listed = shares_through(counts, values, {}, fit);
    for (const Share& s : firsts) listed = listed && shares_through(counts, values, s, fit);
    Learned out;
    if (fit.empty()) return out;
    out.fits = true, out.formula = fit.front();
    if (!listed) {
        // The count in the middle of the widest gap; where there is none, every count was seen.
        int64_t gap = 1;
        for (size_t i = 1; i < counts.size(); ++i)
            if (counts[i] - counts[i - 1] > gap) {
                gap = counts[i] - counts[i - 1];
                out.ask = counts[i - 1] + gap / 2;
            }
        return out;
    }
    size_t left = fit.size();
    Counts at(fit.size());
    for (int64_t n = lo; n <= hi; ++n) {
        for (size_t i = 0; i < fit.size(); ++i) at[i] = fit[i].at(n);
        std::sort(at.begin(), at.end());
        if (at.front() == at.back()) continue;
        size_t most = 0, run = 0;
        for (size_t i = 0; i < at.size(); ++i) {
            run = i > 0 && at[i] == at[i - 1] ? run + 1 : 1;
            most = std::max(most, run);
        }
        if (out.ask == 0 || most < left) left = most, out.ask = n;
    }
    return out;
}

}  // namespace tkv_rows
