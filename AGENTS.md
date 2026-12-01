# Project reporting

When work changes the implementation, dataset, evaluation, milestone package, or experiment results, update PROJECT_REPORT.md in the same change. Record the date, what changed, why it matters, and the evidence or verification result. Preserve earlier results when a later run supersedes them and keep planned work distinguishable from completed work.

## Frozen test set

Preserve the submitted Milestone 1 test set byte for byte, including both repository copies of `data/2026-12-01/test.csv` and the copy in `milestone-1.zip`. Use the development set to guide changes. Score and record the first version before implementing the first experimental change, then use the same frozen test set for the final comparison.

## Experiment logging

When running a project experiment, save the outputs under a distinct path and append one entry to EXPERIMENT_LOG.md with the date, commit, version or change, dataset split, cost, and a link to the saved evidence. Do this for repeats and failed runs too. Preserve the Milestone 2 entries at the start of the log and append subsequent runs. Link quantitative results in PROJECT_REPORT.md to the saved evidence.


## Read me
Unless under specific request, don't modify the read me with the project proposal
