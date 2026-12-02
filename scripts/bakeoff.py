#!/usr/bin/env python3
"""Standing bake-off lab CLI: prepare, collect, status."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def lab_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _load_yaml(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore
    except ImportError:
        yaml = None
    if yaml is not None:
        data = yaml.safe_load(text)
        return data or {}
    return _minimal_yaml(text)


def _minimal_yaml(text: str) -> dict[str, Any]:
    """Small subset sufficient for this lab's config files."""
    try:
        import yaml  # noqa: F401
    except ImportError:
        pass
    # Prefer PyYAML when present; otherwise a tiny inductive parser
    # for the files we actually ship (maps, lists of maps, scalars, | blocks).
    return _parse_simple_yaml(text)


def _parse_simple_yaml(text: str) -> Any:
    lines = text.splitlines()
    # strip full-line comments and trailing spaces, keep blanks for block ends
    cleaned: list[str] = []
    for line in lines:
        if re.match(r"^\s*#", line):
            continue
        cleaned.append(line.rstrip())
    # drop leading/trailing empty
    while cleaned and not cleaned[0].strip():
        cleaned.pop(0)
    while cleaned and not cleaned[-1].strip():
        cleaned.pop()
    idx = 0

    def indent_of(s: str) -> int:
        return len(s) - len(s.lstrip(" "))

    def parse_value(raw: str, base_indent: int, start: int) -> tuple[Any, int]:
        raw = raw.strip()
        if raw == "|":
            block: list[str] = []
            i = start
            while i < len(cleaned):
                if not cleaned[i].strip():
                    block.append("")
                    i += 1
                    continue
                if indent_of(cleaned[i]) <= base_indent:
                    break
                block.append(cleaned[i][base_indent + 2 :] if indent_of(cleaned[i]) >= base_indent + 2 else cleaned[i].lstrip())
                i += 1
            return "\n".join(block).strip("\n"), i
        if raw in ("", "~", "null"):
            return None, start
        if raw in ("true", "True"):
            return True, start
        if raw in ("false", "False"):
            return False, start
        if (raw.startswith('"') and raw.endswith('"')) or (raw.startswith("'") and raw.endswith("'")):
            return raw[1:-1], start
        if raw.startswith("[") and raw.endswith("]"):
            inner = raw[1:-1].strip()
            if not inner:
                return [], start
            items = []
            for part in inner.split(","):
                part = part.strip()
                if (part.startswith('"') and part.endswith('"')) or (part.startswith("'") and part.endswith("'")):
                    part = part[1:-1]
                items.append(part)
            return items, start
        return raw, start

    def parse_block(i: int, min_indent: int) -> tuple[Any, int]:
        if i >= len(cleaned):
            return {}, i
        # skip blanks
        while i < len(cleaned) and not cleaned[i].strip():
            i += 1
        if i >= len(cleaned):
            return {}, i
        if indent_of(cleaned[i]) < min_indent:
            return {}, i
        if cleaned[i].lstrip().startswith("- "):
            return parse_list(i, indent_of(cleaned[i]))
        return parse_map(i, indent_of(cleaned[i]))

    def parse_list(i: int, list_indent: int) -> tuple[list[Any], int]:
        items: list[Any] = []
        while i < len(cleaned):
            if not cleaned[i].strip():
                i += 1
                continue
            ind = indent_of(cleaned[i])
            if ind < list_indent:
                break
            if ind > list_indent:
                raise ValueError(f"bad list indent at: {cleaned[i]!r}")
            if not cleaned[i].lstrip().startswith("- "):
                break
            body = cleaned[i].lstrip()[2:]
            if body and not body.startswith(" ") and ":" in body and not body.startswith("{") and not (body.startswith("'") or body.startswith('"') and body.count(":") == 0):
                # inline map start: "id: qoder-cn" then possible nested
                key, _, val = body.partition(":")
                item: dict[str, Any] = {}
                value, i2 = parse_value(val, ind, i + 1)
                # if value empty, nested
                if val.strip() == "":
                    nested, i = parse_block(i + 1, ind + 2)
                    item[key.strip()] = nested
                else:
                    item[key.strip()] = value
                    i = i2
                    # following keys at ind+2
                    while i < len(cleaned):
                        if not cleaned[i].strip():
                            i += 1
                            continue
                        ni = indent_of(cleaned[i])
                        if ni <= ind:
                            break
                        if cleaned[i].lstrip().startswith("- "):
                            break
                        k, _, rest = cleaned[i].lstrip().partition(":")
                        if rest.strip() == "" or rest.strip() == "|":
                            if rest.strip() == "|":
                                v, i = parse_value("|", ni, i + 1)
                                item[k.strip()] = v
                            else:
                                v, i = parse_block(i + 1, ni + 2)
                                item[k.strip()] = v
                        else:
                            v, i = parse_value(rest, ni, i + 1)
                            item[k.strip()] = v
                items.append(item)
            elif body == "" or body == "|":
                val, i = parse_block(i + 1, ind + 2)
                items.append(val)
            else:
                val, i = parse_value(body, ind, i + 1)
                items.append(val)
        return items, i

    def parse_map(i: int, map_indent: int) -> tuple[dict[str, Any], int]:
        result: dict[str, Any] = {}
        while i < len(cleaned):
            if not cleaned[i].strip():
                i += 1
                continue
            ind = indent_of(cleaned[i])
            if ind < map_indent:
                break
            if cleaned[i].lstrip().startswith("- "):
                break
            if ind > map_indent:
                raise ValueError(f"bad map indent at: {cleaned[i]!r}")
            key, _, rest = cleaned[i].lstrip().partition(":")
            key = key.strip()
            rest_s = rest.strip()
            if rest_s == "|":
                val, i = parse_value("|", ind, i + 1)
                result[key] = val
            elif rest_s == "":
                val, i = parse_block(i + 1, ind + 2)
                result[key] = val
            else:
                val, i = parse_value(rest, ind, i + 1)
                result[key] = val
        return result, i

    data, _ = parse_block(0, 0)
    return data or {}


def load_lab(root: Path) -> dict[str, Any]:
    return _load_yaml(root / "config" / "lab.yaml")


def load_tools(root: Path) -> dict[str, dict[str, Any]]:
    data = _load_yaml(root / "config" / "tools.yaml")
    tools = {}
    for item in data.get("tools") or []:
        tools[str(item["id"])] = item
    return tools


def load_round(root: Path, round_id: str) -> dict[str, Any]:
    path = root / "rounds" / round_id / "round.yaml"
    if not path.is_file():
        raise SystemExit(f"round not found: {path}")
    return _load_yaml(path)


def load_suite(root: Path, suite_id: str) -> dict[str, Any]:
    path = root / "suites" / suite_id / "suite.yaml"
    if not path.is_file():
        raise SystemExit(f"suite not found: {path}")
    data = _load_yaml(path)
    data["_dir"] = path.parent
    return data


def resolve_path(root: Path, value: str | None) -> Path | None:
    if not value:
        return None
    p = Path(os.path.expandvars(os.path.expanduser(value)))
    if not p.is_absolute():
        p = (root / p).resolve()
    return p


def task_spec(suite: dict[str, Any], task_id: str) -> dict[str, Any]:
    wanted = str(task_id).lstrip("0") or "0"
    for item in suite.get("tasks") or []:
        if str(item.get("id")).lstrip("0") == wanted or str(item.get("id")) == str(task_id):
            return item
    raise SystemExit(f"task {task_id} not in suite {suite.get('id')}")


def now_shanghai() -> dt.datetime:
    # lab machines should already be Asia/Shanghai; fall back to +8
    tz = dt.timezone(dt.timedelta(hours=8))
    return dt.datetime.now(tz)


def run_id_now() -> tuple[str, str]:
    n = now_shanghai()
    return n.strftime("%Y%m%d-%H%M%S"), n.strftime("%Y-%m-%d")


def git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, check=check, text=True, capture_output=True)


def tool_allowed(round_cfg: dict[str, Any], tool_id: str) -> None:
    ids = [str(t["id"] if isinstance(t, dict) else t) for t in (round_cfg.get("tools") or [])]
    if tool_id not in ids:
        raise SystemExit(f"tool {tool_id} is not in this round; listed: {', '.join(ids)}")


def cmd_prepare(args: argparse.Namespace) -> int:
    root = lab_root()
    lab = load_lab(root)
    rnd = load_round(root, args.round)
    suite = load_suite(root, str(rnd["suite"]))
    tools = load_tools(root)
    tool_allowed(rnd, args.tool)
    if args.tool not in tools:
        raise SystemExit(f"unknown tool id {args.tool}; add it to config/tools.yaml first")
    task = task_spec(suite, args.task)
    tag = str(rnd.get("snapshot_tag") or suite.get("snapshot_tag") or "bakeoff-v0")

    repo = resolve_path(root, args.repo) if args.repo else resolve_path(root, (lab.get("repos") or {}).get(suite["id"]))
    if repo is None or not (repo / ".git").exists():
        raise SystemExit(
            "cannot find the subject git repo. Set repos."
            f"{suite['id']} in config/lab.yaml or pass --repo"
        )

    # confirm tag
    probe = git(repo, "rev-parse", "--verify", tag, check=False)
    if probe.returncode != 0:
        raise SystemExit(
            f"snapshot tag {tag} not found in {repo}. "
            "Apply the suite baseline patch, make tests green, and tag it first."
        )

    work_root = resolve_path(root, lab.get("work_root") or "runs/work")
    dest = work_root / args.round / f"{args.tool}-task{task['id']}"
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "clone", "--local", "--no-hardlinks", str(repo), str(dest)],
        check=True,
    )
    git(dest, "checkout", tag)

    suite_dir: Path = suite["_dir"]
    for step in task.get("install") or []:
        if "copy" in step:
            src = suite_dir / task["dir"] / step["copy"]
            to = dest / step["to"]
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, to)
        elif "apply" in step:
            patch = suite_dir / task["dir"] / step["apply"]
            applied = git(dest, "apply", str(patch), check=False)
            if applied.returncode != 0:
                raise SystemExit(applied.stderr or applied.stdout or "git apply failed")

    instruction = suite_dir / task["instruction"] if task.get("instruction") else None
    meta = {
        "round_id": args.round,
        "suite": suite["id"],
        "tool": args.tool,
        "task": str(task["id"]),
        "snapshot_tag": tag,
        "work_tree": str(dest),
        "instruction": str(instruction) if instruction else "",
        "hide_patch_from_agent": bool(task.get("hide_patch_from_agent")),
        "prepared_at": now_shanghai().isoformat(),
    }
    (dest / ".bakeoff-run.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Work tree ready: {dest}")
    if instruction:
        print(f"Instruction (paste only this): {instruction}")
    if task.get("hide_patch_from_agent"):
        print("This task has a planted patch already applied. Do not show the patch to the agent.")
    print("When finished, run:")
    print(
        f"  python scripts/bakeoff.py collect --round {args.round} --tool {args.tool} "
        f"--task {task['id']} --model \"<model>\" --minutes N --interventions N --data-leaves yes|no|unclear"
    )
    return 0


def append_csv(path: Path, fieldnames: list[str], row: dict[str, str]) -> None:
    new_file = not path.is_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        if new_file:
            writer.writeheader()
        writer.writerow({k: row.get(k, "") for k in fieldnames})


def cmd_collect(args: argparse.Namespace) -> int:
    root = lab_root()
    lab = load_lab(root)
    rnd = load_round(root, args.round)
    suite = load_suite(root, str(rnd["suite"]))
    tools = load_tools(root)
    tool_allowed(rnd, args.tool)
    tool = tools.get(args.tool) or {"id": args.tool, "name": args.tool}
    task = task_spec(suite, args.task)

    work_root = resolve_path(root, lab.get("work_root") or "runs/work")
    work = Path(args.work) if args.work else work_root / args.round / f"{args.tool}-task{task['id']}"
    if not work.is_dir():
        raise SystemExit(f"work tree not found: {work}")

    rid, test_date = run_id_now()
    local_results = resolve_path(root, lab.get("local_results") or "runs/results")
    local_dir = local_results / args.round / f"{args.tool}-task{task['id']}-{rid}"
    local_dir.mkdir(parents=True, exist_ok=True)

    test_cwd = work / str(suite.get("test_cwd") or ".")
    test_cmd = str(suite.get("test_command") or "go test ./...").split()
    log_path = local_dir / "go-test.log"
    proc = subprocess.run(test_cmd, cwd=test_cwd, text=True, capture_output=True)
    log_path.write_text((proc.stdout or "") + (proc.stderr or ""), encoding="utf-8")
    tests = "pass" if proc.returncode == 0 else "fail"

    def git_out(*a: str) -> str:
        r = git(work, *a, check=False)
        return r.stdout or r.stderr or ""

    (local_dir / "diff.stat").write_text(git_out("diff", "--stat"), encoding="utf-8")
    (local_dir / "diff.patch").write_text(git_out("diff"), encoding="utf-8")
    (local_dir / "status.txt").write_text(git_out("status", "--short"), encoding="utf-8")
    if task.get("instruction"):
        src_i = suite["_dir"] / task["instruction"]
        if src_i.is_file():
            shutil.copy2(src_i, local_dir / "instruction.md")

    completion = "yes" if proc.returncode == 0 else "no"
    model = args.model or ""
    notes = args.notes or ""
    meta = {
        "run_id": rid,
        "round_id": args.round,
        "suite": suite["id"],
        "task": str(task["id"]),
        "tool": args.tool,
        "tool_name": tool.get("name", args.tool),
        "model": model,
        "plan": args.plan or "",
        "test_date": test_date,
        "independent_completion": completion,
        "human_interventions": args.interventions or "",
        "tests": tests,
        "diff_cleanliness": args.diff_cleanliness or "",
        "time_minutes": args.minutes or "",
        "data_leaving_machine": args.data_leaves or "unclear",
        "work_tree": str(work),
        "results_path": str(local_dir),
        "notes": notes,
        "collected_at": now_shanghai().isoformat(),
        "head": git_out("rev-parse", "--short", "HEAD").strip(),
        "test_exit": proc.returncode,
    }
    (local_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    registry = root / "registry" / "runs.csv"
    fields = [
        "run_id", "round_id", "suite", "task", "tool", "model", "plan", "test_date",
        "independent_completion", "human_interventions", "tests", "diff_cleanliness",
        "time_minutes", "data_leaving_machine", "work_tree", "results_path",
        "public_path", "notes",
    ]

    public_path = ""
    results_repo = resolve_path(root, lab.get("results_repo") or "../china-ai-in-production")
    if results_repo and results_repo.is_dir():
        pub = results_repo / "bakeoffs" / args.round / f"{args.tool}-task{task['id']}-{rid}"
        pub.parent.mkdir(parents=True, exist_ok=True)
        if pub.exists():
            shutil.rmtree(pub)
        shutil.copytree(local_dir, pub)
        public_path = str(pub.relative_to(results_repo)).replace("\\", "/")
        scorecard = results_repo / "methods" / "coding-agent-scorecard.csv"
        rel_notes = f"see {public_path}/"
        if notes:
            rel_notes = notes + " " + rel_notes
        append_csv(
            scorecard,
            [
                "test_date", "product", "plan", "independent_completion",
                "human_interventions", "tests", "diff_cleanliness", "time_minutes",
                "data_leaving_machine", "notes",
            ],
            {
                "test_date": test_date,
                "product": f"{tool.get('name', args.tool)} / {suite['id']} / task {task['id']}",
                "plan": args.plan or model,
                "independent_completion": completion,
                "human_interventions": args.interventions or "",
                "tests": tests,
                "diff_cleanliness": args.diff_cleanliness or "",
                "time_minutes": args.minutes or "",
                "data_leaving_machine": args.data_leaves or "unclear",
                "notes": rel_notes,
            },
        )

    meta["public_path"] = public_path
    (local_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    append_csv(registry, fields, {k: str(meta.get(k, "") or "") for k in fields})

    print(f"Tests: {tests} (log at {log_path})")
    print(f"Local results: {local_dir}")
    if public_path:
        print(f"Copied to results repo: {public_path}")
    print("Review diff cleanliness and model/plan notes before you push the results repo.")
    return 0 if proc.returncode == 0 else 1


def cmd_status(args: argparse.Namespace) -> int:
    root = lab_root()
    rnd = load_round(root, args.round)
    tools = [str(t["id"] if isinstance(t, dict) else t) for t in (rnd.get("tools") or [])]
    tasks = [str(t) for t in (rnd.get("tasks") or ["1", "2", "3", "4"])]
    catalog = load_tools(root)
    registry = root / "registry" / "runs.csv"
    rows = []
    if registry.is_file():
        with registry.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("round_id") == args.round:
                    rows.append(row)

    def latest(tool: str, task: str) -> dict[str, str] | None:
        found = [r for r in rows if r.get("tool") == tool and str(r.get("task")) == str(task)]
        return found[-1] if found else None

    print(f"Round {args.round}  suite={rnd.get('suite')}  snapshot={rnd.get('snapshot_tag')}")
    header = f"{'tool':<14}" + "".join(f"{'task ' + t:>14}" for t in tasks)
    print(header)
    for tool in tools:
        label = (catalog.get(tool) or {}).get("name") or tool
        cells = []
        for task in tasks:
            row = latest(tool, task)
            if not row:
                cells.append("—")
            else:
                mark = row.get("tests") or "?"
                cells.append(f"{mark}/{row.get('run_id')}")
        print(f"{tool:<14}" + "".join(f"{c:>14}" for c in cells) + f"    ({label})")
    expected = len(tools) * len(tasks)
    done = sum(1 for t in tools for k in tasks if latest(t, k))
    print(f"Completed {done} of {expected} runs (latest run per tool×task). Re-runs are kept in registry/runs.csv.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Standing bake-off lab")
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("prepare", help="Create a clean work tree for one run")
    pr.add_argument("--round", required=True)
    pr.add_argument("--tool", required=True)
    pr.add_argument("--task", required=True)
    pr.add_argument("--repo", default="")
    pr.set_defaults(func=cmd_prepare)

    cl = sub.add_parser("collect", help="Record tests, diff, and scorecard rows")
    cl.add_argument("--round", required=True)
    cl.add_argument("--tool", required=True)
    cl.add_argument("--task", required=True)
    cl.add_argument("--work", default="", help="Override work tree path")
    cl.add_argument("--model", default="")
    cl.add_argument("--plan", default="")
    cl.add_argument("--minutes", default="")
    cl.add_argument("--interventions", default="")
    cl.add_argument("--data-leaves", dest="data_leaves", default="unclear")
    cl.add_argument("--diff-cleanliness", dest="diff_cleanliness", default="")
    cl.add_argument("--notes", default="")
    cl.set_defaults(func=cmd_collect)

    st = sub.add_parser("status", help="Show the tool × task matrix for a round")
    st.add_argument("--round", required=True)
    st.set_defaults(func=cmd_status)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
