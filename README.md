# MIPS Compiler with Optimizations

Python 3.10+ compiler: small integer language -> MIPS32 assembly, run in MARS.

## Quick start
```bash
python --version                       # needs 3.10+
pip install pytest                     # only dependency (tests)
python compiler.py tests/samples/sample0.txt -o out.asm            # baseline (--opt none)
python compiler.py tests/samples/sample0.txt -o out_cf.asm --opt cf
python compiler.py --list-opts
java -jar Mars.jar nc ic out.asm       # run it (nc = no banner, ic = executed instruction count)
python run_tests.py --mars Mars.jar    # correctness + benchmarks -> build/results.md
python -m pytest -q                    # unit tests
```

## Pipeline
`Lexer -> Parser (AST) -> semantic check -> AST passes -> CodeGenerator -> MIPS passes -> .asm`

| Stage | File |
|---|---|
| tokens / AST / errors | `mipsc/lexer.py`, `mipsc/parser.py`, `mipsc/ast_nodes.py`, `mipsc/errors.py` |
| semantic errors | `mipsc/semantic.py` |
| naive baseline codegen | `mipsc/codegen.py` (every variable in memory as `v_<name>`) |
| MIPS line helpers | `mipsc/mips_ir.py` |
| optimizations (one file each) | `optimizations/<flag>.py` ending in `PASS = YourClass` |

## Language grammar
TODO(M2): paste the frozen grammar from the docstring of `mipsc/parser.py`.

## Optimization flags
`cf` constant folding - `dce` dead code elimination - `sr` strength reduction -
`peep` peephole - `ldst` redundant load/store elimination.   Combine: `--opt cf,dce`, everything: `--opt all`.

## Team rules (read once)
* Branches: `feature/<part1-topic>` for Part 1, `opt/<flag>` for your optimization. Never push to `main`; open a PR, one reviewer.
* Commit from YOUR account, small and often (at least every working session). Message style: `cf: fold nested constant expressions`.
* Touch only your own files. `mipsc/ast_nodes.py` is frozen: change = PR approved by all five.
* A pass must keep `print` output identical to baseline: `python run_tests.py` must show PASS before you open a PR.
* Test files: `tests/samples/sampleN.txt`; each member owns two (see PLAN.md for numbering).

## Reproducing measurements
`python run_tests.py --mars Mars.jar` -> `build/sampleN_output*.asm`, `build/results.csv`, `build/results.md`.
Shared metric = instruction lines in `.text` (no labels/directives/comments/blank). Reduction % = (baseline - optimized) / baseline x 100.
