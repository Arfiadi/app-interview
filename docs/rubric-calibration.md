# Rubric calibration

The rubric is formative guidance, not a hiring decision. Do not change its dimensions or level expectations based on unreviewed model output.

## Build the reviewed set

1. Collect consented, anonymized interview answers across Internship, Junior, Mid-Level, Senior, and Managerial levels and multiple role families.
2. Have two reviewers independently score each answer on relevance, ownership, evidence, and reasoning from 1 to 4. Resolve disagreements before treating the scores as reference labels.
3. Run those same examples through the current model, prompt, and rubric version. Keep only the case ID, level, human scores, and model scores in the JSONL dataset; exclude names and raw answers from the metric file.
4. Start with at least 20 reviewed examples per level. Report exact agreement, within-one-point agreement, mean absolute error, and signed bias by dimension and level.
5. Review systematic gaps with the raters. Change the rubric or prompt only when the examples support the change, increment `RUBRIC_VERSION`, then rerun the full set and compare reports.

## Dataset format

Use one JSON object per line:

```json
{"case_id":"anon-001","level":"Junior","human_scores":{"relevance":3,"ownership":2,"evidence":2,"reasoning":3},"model_scores":{"relevance":3,"ownership":3,"evidence":2,"reasoning":2}}
```

The values above illustrate the file format only; they are not benchmark labels. Do not use them as calibration evidence.

## Run the report

From the repository root:

```bash
python -m backend.scripts.evaluate_rubric_calibration path/to/reviewed-scores.jsonl
```

The command exits with status 2 while any level has fewer than 20 examples. The report describes agreement; it does not automatically tune scores or claim the rubric is calibrated.
