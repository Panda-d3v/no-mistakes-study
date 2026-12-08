# Amendment 5: correct upstream EvalPlus success bookkeeping; preserve all original scores

Recorded 2026-10-24 America/Chicago (2026-10-25 UTC), after the user requested exploratory pilot correctness review. No main generation exists. Candidate solutions, benchmark bytes/tests, prompts and model settings are unchanged.

## Observed defect and evidence

The first official evaluation (eval-v1) reported 83/100 pilot successes. All ten HumanEval/32 outputs failed. A separate trusted-reference check, entirely inside the same restricted Docker image, found that the official canonical solution for HumanEval/32 also fails both suites; the other nine canonical references passed. This made the initial task-32 scores invalid for interpretation. The first reference-check wrapper attempt imported the evaluator before setting its dataset override and attempted a blocked download; that infrastructure failure was retained and corrected without enabling networking. The second check established the canonical failure.

Pinned EvalPlus 0.3.1's `find_zero` special-oracle success path asserts the polynomial residual and immediately continues, skipping the shared `details[i]=True` and `progress.value += 1` bookkeeping. The outer checker then reports failure because the number of recorded successes differs from the number of inputs. This makes even correct solutions fail the task. The upstream master implementation includes both missing statements before the continue.

Primary sources checked 2026-10-25 UTC:
- https://raw.githubusercontent.com/evalplus/evalplus/v0.3.1/evalplus/eval/__init__.py
- https://raw.githubusercontent.com/evalplus/evalplus/master/evalplus/eval/__init__.py

## Minimal, reproducible correction

Keep the hash-pinned EvalPlus 0.3.1 dependency and apply only those two upstream bookkeeping statements when building a new evaluator image, no-mistakes-eval:0.1.1. The patch refuses any package source whose SHA256 differs from `76857b678cddca08dcaf54d7927b9a77826715cf657654ca5baf6c2b267f4c34`. It records both original and patched source hashes in the image. The polynomial residual assertion, tolerance, reference solution and all original/extended inputs remain unchanged. No candidate code is repaired or regenerated.

Add explicit correct/wrong `find_zero` selftests and the official HumanEval/32 canonical integration check. The evaluator now supports a separately validated image per evaluation version without changing the original run's generation manifest or sandbox identity. A new image cannot be used without successful version-specific sandbox validation. The main configuration's future evaluator image is updated; existing run configurations remain immutable.

## Reevaluation and interpretation

Retain eval-v1 and its initial analysis as superseded diagnostic evidence. Reevaluate all 100 preserved outputs using a new eval-v2-findzero-fix version, rather than selectively updating favorable scores or excluding the affected task. Produce a separate corrected pilot review. Report any changed outcomes and confirm whether changes outside task 32 occur. Record that comparative pilot correctness had already been seen when this evaluator defect was corrected; no prompt/decoding/benchmark selection is based on those comparisons.

Do not interpret the initial 83% as verified model accuracy. The corrected evaluator must pass the trusted-reference checks before corrected estimates are reported. Main collection remains paused and requires a future technical freeze with this evaluator correction and the server-version controls.

## Additional canonical-reference limitation found during correction

After the bookkeeping backport, the official HumanEval/32 canonical reference passes all 100 original inputs but fails extended tests. A reference-only in-container diagnostic independently applied the **unchanged official polynomial residual oracle** to its recorded outputs: 7 of 788 extended inputs exceeded the existing absolute tolerance of 0.0001 (largest residual about 2.81e20). This is distinct from the bookkeeping bug: the canonical algorithm itself does not meet the official extended criterion on those inputs.

The expanded validation therefore compares the official checker's status to the status independently implied by those unchanged residual checks. It expects base pass and plus fail for this canonical reference, records the failed counts explicitly, and still requires analytically correct/wrong toy root examples to pass/fail as intended. All other selected official references must pass both suites. This is not a change to candidate scoring, benchmark inputs, tolerance or canonical code. No reference is repaired. The full task remains in every primary denominator and every candidate still faces the original strict oracle. Reports must disclose this benchmark/reference limitation; no assertion that every canonical reference passes is permitted.

The initial patched image failed an overstrong canonical-always-pass selftest and collected no candidate scores. Its validation attempt remains preserved. A corrected selftest checks oracle consistency rather than declaring the imperfect canonical algorithm infallible. The dependency backport remains exactly the same two bookkeeping statements.
