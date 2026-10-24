# Rubric calibration

The rubric is formative guidance, not a hiring decision. Do not change its dimensions or level expectations based on unreviewed model output.

## Build the reviewed set

1. Collect consented, anonymized interview answers across Internship, Junior, Mid-Level, Senior, and Managerial levels and multiple role families.
2. Have the same two reviewers per level independently score each answer on relevance, ownership, evidence, and reasoning from 1 to 4. Use stable anonymous reviewer IDs, adjudicate disagreements, and record the adjudicated score separately.
3. Run those same examples through the current model, prompt, and rubric version. Keep only an anonymous case ID, level, anonymous reviewer IDs and scores, adjudicated scores, and model scores in the JSONL dataset; exclude names and raw answers from the metric file.
4. Start with at least 20 reviewed examples per level. Review inter-rater agreement and model-versus-adjudicated exact agreement, within-one-point agreement, mean absolute error, signed bias, and quadratic weighted kappa by dimension and level. Kappa is reported as null when expected disagreement is zero.
5. Review systematic gaps with the raters. Change the rubric or prompt only when the examples support the change, increment `RUBRIC_VERSION`, then rerun the full set and compare reports.

Before collecting labels, agree on a minimum acceptable inter-rater agreement and an escalation process for dimensions where reviewers disagree. The 20-example minimum is an initial operational floor, not evidence that the sample is statistically sufficient. Keep each evaluation run on one model and prompt version; record the model ID, prompt/template version, rubric version, and code revision with the report because the JSONL schema does not enforce those versions per case.

## Dataset format

Use one JSON object per line. The same anonymous reviewer pair must be used for every example in a level. `reviewer_id` must be a stable alias, not a reviewer name:

```json
{"case_id":"anon-001","level":"Junior","reviewers":[{"reviewer_id":"rater-a","scores":{"relevance":3,"ownership":2,"evidence":2,"reasoning":3}},{"reviewer_id":"rater-b","scores":{"relevance":3,"ownership":3,"evidence":2,"reasoning":3}}],"adjudicated_scores":{"relevance":3,"ownership":3,"evidence":2,"reasoning":3},"model_scores":{"relevance":3,"ownership":3,"evidence":2,"reasoning":2}}
```

The values above illustrate the file format only; they are not benchmark labels. Do not use them as calibration evidence.
The tool rejects extra dataset or reviewer fields, so raw answers and direct identifiers cannot be accidentally included in the calibration file.

## Run the report

From the repository root:

```bash
python -m backend.scripts.evaluate_rubric_calibration path/to/reviewed-scores.jsonl
```

The command exits with status 2 while any level has fewer than 20 examples. The report describes agreement; it does not automatically tune scores or claim the rubric is calibrated.
