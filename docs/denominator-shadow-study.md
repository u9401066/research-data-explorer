# Shadow review of denominator and minimum-count claims

## Development protocol, 2026-12-03

This protocol was written after inspecting the public fifth ovarian development run, including its accepted whole-table denominator and its rejected minimum-count sentences. Its independent sentence ratings have not been seen by the developer. The evidence is exploratory.

The unit is an original sentence, split with the run's `sentence_slices`. Include every sentence containing 分母, 至少, 最少, 除以, 自由度 or case-insensitive `n\s*[-−－]\s*1`. Report all submitted sentences, included occurrences, unique exact UTF-8 sentence hashes, and the number with independent ratings. Analyse unique sentences and repeated submissions separately. An ambiguous or unrelated method assertion counts toward coverage and can receive an indeterminate result.

The native checks cover an explicit shared denominator for all calculations, an explicit minimum count for named estimators, and a named sample-standard-deviation divisor. A declared minimum sample requirement of two can be contradicted for an arithmetic mean or sample median by their single-observation definition. A universal shared-denominator statement needs both the whole-dataset and grouped calculation context and two demonstrably different divisors. Restrictive, conditional, quoted or negated claims can require abstention. Do not infer the meaning of adjacent quantities from matching numeric values.

Write the implementation and non-medical cases before opening the independent ratings. Exclude any held-out study. Use synthetic inventorial and weather measurements with changed group names, unequal groups, missing measurements, and singleton/empty groups. Include valid statements, unsupported statements, ambiguous language, and the same number serving different roles. Preserve the original evidence identifier, hash, JSON pointer, native method and the original author span. No model call, manuscript text, or feedback to the resident is needed.

Report the number of independently false claims detected, false flags among true claims, and inconclusive predictions. For the existing baseline count an issue only when its diagnosed reason addresses the denominator relationship under examination. A rejection for length, a malformed card, or another scientific claim is an unrelated decision. Report unresolved gold labels separately from sensitivity and false-flag denominators. Do not estimate clinical correctness from this run or enable a publication gate.
