# 第二周：hxxDiscourseDevKit 对照

本轮配置见同目录 `round.yaml`。套件与任务夹具见 `../../suites/hxx-discourse-devkit/`。总方案见仓库根目录 `评测体系.md`。

被测仓库是 [hxxDiscourseDevKit](https://github.com/hxxopen/hxxDiscourseDevKit)，不是本仓库。

## 开始前

1. 把 `config/lab.yaml` 里的 `repos.hxx-discourse-devkit` 改成你的本地 DevKit 路径。
2. 按 `suites/hxx-discourse-devkit/baseline/README.md`，在 DevKit 仓库合入基准补丁，确认 `cd src && go test ./...` 全绿，打上 `bakeoff-v0`。
3. 四个任务不要合进 DevKit 主分支。

## 跑一个组合

在 Git Bash 或 WSL 中，于本仓库根目录执行：

```bash
python scripts/bakeoff.py prepare --round 2026-w02-discourse-devkit --tool qoder-cn --task 1
# 在打印出的工作区里启动代理，只粘贴该任务 instruction.md
python scripts/bakeoff.py collect --round 2026-w02-discourse-devkit --tool qoder-cn --task 1 \
  --model "当天实际模型名" --minutes 25 --interventions 1 --data-leaves no
```

查看本轮矩阵：

```bash
python scripts/bakeoff.py status --round 2026-w02-discourse-devkit
```

本轮共 3 个工具 × 4 个任务 = 12 次 run。全部完成后，检查本仓库的评分表和 `bakeoffs/2026-w02-discourse-devkit/`，再推送并写第二篇对照文。
