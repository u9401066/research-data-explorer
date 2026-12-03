# Shadow review of denominator and minimum-count claims

## Development protocol, 2026-12-03

This protocol was written after inspecting the public fifth ovarian development run, including its accepted whole-table denominator and its rejected minimum-count sentences. Its independent sentence ratings have not been seen by the developer. The evidence is exploratory.

The unit is an original sentence, split with the run's `sentence_slices`. Include every sentence containing 分母, 至少, 最少, 除以, 自由度 or case-insensitive `n\s*[-−－]\s*1`. Report all submitted sentences, included occurrences, unique exact UTF-8 sentence hashes, and the number with independent ratings. Analyse unique sentences and repeated submissions separately. An ambiguous or unrelated method assertion counts toward coverage and can receive an indeterminate result.

The native checks cover an explicit shared denominator for all calculations, an explicit minimum count for named estimators, and a named sample-standard-deviation divisor. A declared minimum sample requirement of two can be contradicted for an arithmetic mean or sample median by their single-observation definition. A universal shared-denominator statement needs both the whole-dataset and grouped calculation context and two demonstrably different divisors. Restrictive, conditional, quoted or negated claims can require abstention. Do not infer the meaning of adjacent quantities from matching numeric values.

Write the implementation and non-medical cases before opening the independent ratings. Exclude any held-out study. Use synthetic inventorial and weather measurements with changed group names, unequal groups, missing measurements, and singleton/empty groups. Include valid statements, unsupported statements, ambiguous language, and the same number serving different roles. Preserve the original evidence identifier, hash, JSON pointer, native method and the original author span. No model call, manuscript text, or feedback to the resident is needed.

Report the number of independently false claims detected, false flags among true claims, and inconclusive predictions. For the existing baseline count an issue only when its diagnosed reason addresses the denominator relationship under examination. A rejection for length, a malformed card, or another scientific claim is an unrelated decision. Report unresolved gold labels separately from sensitivity and false-flag denominators. Do not estimate clinical correctness from this run or enable a publication gate.

## Frozen developer output before independent ratings

The public archive SHA-256 is `facf20b3037c7875e48415de2bfc6a3d34d1ba229b983773a66d51d478189090`. The UTF-8 LF JSON produced by the replay script has SHA-256 `1ad20ed7de1e6c404ac2bf1e34d6c06f3d1a6d7949f18c03062a004b8f171c15`. The run yielded 447 sentences across 162 reviews. The screen retained 93 sentence occurrences and 25 unique sentences. The frozen detector classified two unique sentences as contradicted, three as supported, and twenty as indeterminate. The corresponding counts across occurrences were 4, 6, and 83. No independent reader ratings had been opened when these predictions were frozen.

```shell
python scripts/replay_denominator_shadow.py events.zip --archive-sha256 facf20b3037c7875e48415de2bfc6a3d34d1ba229b983773a66d51d478189090 --output predictions.json
```

Install this RDE checkout or set `PYTHONPATH` to its `src` directory. The archive reader checks the pinned bytes, job and approved source, the six successful MCP observations, and each author's review digest. The optional `resident_exploration` operation `shadow_denominators` reads a specific v3 turn and attempt after its review is sealed. Its input uses the run's usual identifiers and scope with an empty response. It does not participate in the review or assembly disposition.
