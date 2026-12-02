# china-ai-in-production

Measured tests of Chinese AI models, APIs, and coding agents in production — methods, logs, and a dated cost-and-quality ledger.

This repository is both the public, checkable record and the standing evaluation lab: methods, scorecards, raw logs, the dated ledger, plus the suites, rounds, and scripts used to produce them. The essays are published on Substack. When a number in an essay and a number in this repository disagree, trust the dated file here.

Subject repositories (the projects being evaluated) stay outside this repo. The first subject is [hxxDiscourseDevKit](https://github.com/hxxopen/hxxDiscourseDevKit). Do not merge bake-off tasks or scripts into a subject repo. Do not open this repository as the coding agent's workspace; the agent only sees the prepared work tree of the subject snapshot.

## Contents

- [`methods/`](methods/) — evaluation protocol and blank scorecards
- [`bakeoffs/`](bakeoffs/) — coding-agent bake-off records, grouped by round
- [`ledger/`](ledger/) — dated cost-and-quality ledger
- [`评测体系.md`](评测体系.md) — standing lab scheme (suites, rounds, runs)
- [`config/`](config/) — local paths, tool catalog, scoring dimensions
- [`suites/`](suites/) — per-subject snapshots, fixtures, and tasks
- [`rounds/`](rounds/) — dated campaigns that pick a suite and a tool list
- [`scripts/`](scripts/) — `prepare`, `collect`, and `status`

## How to run a bake-off

Edit `config/lab.yaml` so `repos` points at your local clone of the subject project. Then, in Git Bash or WSL, from this repository root:

```bash
python scripts/bakeoff.py prepare --round 2026-w02-discourse-devkit --tool qoder-cn --task 1
# Open the printed work tree in the coding agent and paste only that task's instruction.
python scripts/bakeoff.py collect --round 2026-w02-discourse-devkit --tool qoder-cn --task 1 \
  --model "model name used that day" --minutes 25 --interventions 1 --data-leaves no
python scripts/bakeoff.py status --round 2026-w02-discourse-devkit
```

Published records land in `bakeoffs/<round-id>/`. The operator work trees under `runs/` are gitignored.

## How to read this

- Official prices are taken from the vendor's page on the test date, with a link where possible.
- Scores, costs, and logs come from runs that were actually performed. They are not generated.
- If a number is later found to be wrong, it is corrected with a dated amendment, not a silent overwrite.
- The essays can go stale. The ledger should not.

This material is for general information. It is not investment advice, and it is not a recommendation to buy or sell any security.

## License

MIT. See [LICENSE](LICENSE).
