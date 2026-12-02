# Bake-offs

Dated records for each coding-agent bake-off live here, one folder per round:

`bakeoffs/<round-id>/<tool>-task<n>-<run-id>/`

Each run folder holds the instruction, product and model notes, `go test` (or the suite's test command) logs, and the diff. Scores are also appended to [`../methods/coding-agent-scorecard.csv`](../methods/coding-agent-scorecard.csv). The protocol is in [`../methods/`](../methods/).

No completed bake-off has been published yet.

The first planned comparison is Qoder CN, CodeBuddy, and Cursor, on the same [hxxDiscourseDevKit](https://github.com/hxxopen/hxxDiscourseDevKit) snapshot (`bakeoff-v0`), as round `2026-w02-discourse-devkit`. Cursor is the global baseline only. Trae remains optional; if a domestic tool cannot be opened, CodeBuddy or Comate may be substituted.
