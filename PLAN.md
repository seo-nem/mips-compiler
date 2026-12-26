# Plan (Dec 12, 2026 -> Jan 5, 2027).  Exam-friendly: ~45-60 min/day is enough if you stay in your lane.

| Member | Part 1 duty | Optimization (own branch) | Test numbers |
|---|---|---|---|
| M1 | lexer + semantic checks + error messages | cf   | sample1, sample2 |
| M2 | parser (grammar owner) | dce  | sample3, sample4 |
| M3 | codegen: expressions / assign / print / .data | sr   | sample5, sample6 |
| M4 | codegen: if / while / for / ternary | peep | sample7, sample8 |
| M5 | codegen: arrays check, functions, return; run_tests.py + MARS setup | ldst | sample9, sample10 |

| Dates | Milestone | Done when |
|---|---|---|
| Dec 12-13 | M0 Scaffold | everyone cloned, `pytest` green, grammar frozen in README, MARS runs sample .asm |
| Dec 14-19 | M1 Part 1 sprint (+ optimizations start on hand-built ASTs / hand-written .asm) | lexer, parser, codegen pieces merged by Dec 19 |
| Dec 20-21 | M2 Baseline freeze | `python run_tests.py` passes sample0 baseline; tag `baseline-v1` |
| Dec 22-27 | M3 Optimizations merged | each `opt/<flag>` PR merged, correctness PASS on all current samples |
| Dec 28-Jan 1 | M4 Tests + measurements | 10 samples done, results.md generated, optional bonus passes |
| Jan 2-4 | M5 Report / README / names sheet | report sections done, repo clean, fresh-clone test |
| Jan 5 | Submit | (aim to submit the evening of Jan 4; Jan 5 is buffer only) |

Daily rule: 1 commit/day minimum while you are working on your item; skip days during your own exams, but never leave more than ~4 days without a commit.
