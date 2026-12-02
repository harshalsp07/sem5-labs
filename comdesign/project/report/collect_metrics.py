#!/usr/bin/env python3
"""Collect live compiler, optimizer, backend, CLI, and codebase metrics into report/evidence.json."""
from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("KB_DB_BIN", str(PROJECT_ROOT / "key-vault/target/debug/kb_db"))

from compose import Runtime, console_run, default_run  # noqa: E402
from demo.presets import PRESETS  # noqa: E402


JOIN_SQL = next(p["source"] for p in PRESETS if p["id"] == "pushdown")
STARTER_SQL = next(p["source"] for p in PRESETS if p["id"] == "starter")
BOTH_SQL = next(p["source"] for p in PRESETS if p["id"] == "both-inputs")
ERR_COL_SQL = next(p["source"] for p in PRESETS if p["id"] == "unknown-column")
ERR_AMB_SQL = next(p["source"] for p in PRESETS if p["id"] == "ambiguous")

CANONICAL_QUERIES = {
    "sql": JOIN_SQL,
    "builder": json.dumps({
        "table": "student",
        "columns": ["student.name", "department.dept_name"],
        "join": {"table": "department", "left": "student.dept_id", "right": "department.id"},
        "filters": [{"column": "student.marks", "op": ">", "value": 80}],
    }),
    "nl": "show student name and department dept_name where student marks > 80",
    "elastic": json.dumps({
        "version": 1,
        "table": "student",
        "_source": ["student.name", "department.dept_name"],
        "join": {"table": "department", "left": "student.dept_id", "right": "department.id"},
        "query": {"bool": {"filter": [{"range": {"student.marks": {"gt": 80}}}]}},
    }),
}


def count_loc(patterns: list[str]) -> tuple[int, int]:
    files = set()
    for pat in patterns:
        for p in PROJECT_ROOT.glob(pat):
            if p.is_file() and "__pycache__" not in p.parts and "target" not in p.parts and "node_modules" not in p.parts:
                files.add(p)
    lines = sum(len(f.read_text(errors="replace").splitlines()) for f in files)
    return len(files), lines


def capture_cli(args: list[str]) -> str:
    res = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "cli.py"), *args],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def run_evidence() -> dict:
    evidence: dict = {}

    # 1. Codebase inventory
    py_n, py_loc = count_loc(["core/*.py", "sql_compiler/*.py", "frontends/*.py", "storage/**/*.py", "api/*.py", "demo/*.py", "*.py"])
    rs_n, rs_loc = count_loc(["key-vault/src/**/*.rs", "key-vault/tests/*.rs"])
    ts_n, ts_loc = count_loc(["console/src/*.ts", "console/src/*.tsx", "console/src/*.css"])
    test_n, test_loc = count_loc(["tests/**/*.py", "console/tests/*.ts"])
    evidence["codebase"] = {
        "python_files": py_n, "python_loc": py_loc,
        "rust_files": rs_n, "rust_loc": rs_loc,
        "console_files": ts_n, "console_loc": ts_loc,
        "test_files": test_n, "test_loc": test_loc,
    }

    # 2. Dataset & pushdown measurements (default-v1 and classroom-60)
    datasets_data = {}
    for ds_id in ("default-v1", "classroom-60"):
        rt = Runtime(warm_engine=True, fixture_set=ds_id)
        try:
            ds_entry = {"catalog": rt.catalog_snapshot(), "queries": {}}
            for qname, qsql in (("pushdown", JOIN_SQL), ("both_inputs", BOTH_SQL), ("starter", STARTER_SQL)):
                b = console_run(qsql, frontend_id="sql", backend="fixtures", runtime=rt, browser_safe=False)
                ds_entry["queries"][qname] = {
                    "metrics": b["metrics"],
                    "rows_count": b["rows"]["count"],
                    "rows_sample": b["rows"]["rows"][:5],
                    "node_stats": b["node_stats"],
                    "plan_diff": b["plan_diff"],
                    "plans_ascii": b["plans_ascii"],
                    "verified": b["sqlite_cross_check"]["passed"],
                }
            datasets_data[ds_id] = ds_entry
        finally:
            rt.close()
    evidence["datasets"] = datasets_data

    # 3. 4x3 Frontend x Backend Verification Matrix & Stage Timings
    matrix = []
    rt = Runtime(warm_engine=True, fixture_set="default-v1")
    try:
        assert rt.engine_status()["available"], f"kb_db unavailable: {rt.engine_status()}"
        # Warmup
        for bkend in ("fixtures", "sqlite", "kb_db"):
            console_run(JOIN_SQL, frontend_id="sql", backend=bkend, runtime=rt, browser_safe=False)

        for fid, src in CANONICAL_QUERIES.items():
            for bkend in ("fixtures", "sqlite", "kb_db"):
                stage_samples: dict[str, list[float]] = {}
                total_samples: list[float] = []
                last_bundle = None
                for _ in range(15):
                    t0 = time.perf_counter_ns()
                    b = console_run(src, frontend_id=fid, backend=bkend, runtime=rt, browser_safe=False)
                    total_samples.append((time.perf_counter_ns() - t0) / 1e6)
                    for st in b["stages"]:
                        stage_samples.setdefault(st["name"], []).append(st["timing_ms"])
                    last_bundle = b
                matrix.append({
                    "frontend": fid,
                    "backend": bkend,
                    "errors": last_bundle["errors"],
                    "rows": last_bundle["rows"]["rows"],
                    "metrics": last_bundle["metrics"],
                    "verified": last_bundle["sqlite_cross_check"]["passed"],
                    "stage_mean_ms": {k: round(statistics.mean(v), 4) for k, v in stage_samples.items()},
                    "total_mean_ms": round(statistics.mean(total_samples), 4),
                    "total_median_ms": round(statistics.median(total_samples), 4),
                })

        # Also run SQL over classroom-60 across all 3 backends for stage breakdown
        rt.reset("classroom-60")
        c60_timings = {}
        for bkend in ("fixtures", "sqlite", "kb_db"):
            stage_samples = {}
            totals = []
            for _ in range(15):
                t0 = time.perf_counter_ns()
                b = console_run(JOIN_SQL, frontend_id="sql", backend=bkend, runtime=rt, browser_safe=False)
                totals.append((time.perf_counter_ns() - t0) / 1e6)
                for st in b["stages"]:
                    stage_samples.setdefault(st["name"], []).append(st["timing_ms"])
            c60_timings[bkend] = {
                "stage_mean_ms": {k: round(statistics.mean(v), 4) for k, v in stage_samples.items()},
                "total_mean_ms": round(statistics.mean(totals), 4),
            }
        evidence["classroom60_timings"] = c60_timings

        # 4. Scaling curve: insert batches into student up to 240 rows (exceeds 5-page buffer pool in kb_db)
        rt.reset("default-v1")
        scaling = []
        # Measure at sizes: 4, 20, 60, 120, 180, 240
        target_sizes = [4, 20, 60, 120, 180, 240]
        cur_id = 5
        for target in target_sizes:
            cur_rows = rt.fixtures.scan("student").rows
            need = target - len(cur_rows)
            if need > 0:
                new_rows = []
                for _ in range(need):
                    marks = 55 + (cur_id * 17) % 45
                    dept = 10 + (cur_id % 3) * 10
                    # Pad name to ~80 chars on larger rows to also exercise multi-page kb_db chains (>5 pages)
                    new_rows.append([cur_id, f"Student_{cur_id:03d}_" + ("x" * 60), marks, dept])
                    cur_id += 1
                rt.insert_rows("student", new_rows)
            b_fix = console_run(JOIN_SQL, frontend_id="sql", backend="fixtures", runtime=rt, browser_safe=False)
            b_kb = console_run(JOIN_SQL, frontend_id="sql", backend="kb_db", runtime=rt, browser_safe=False)
            assert b_fix["rows"]["rows"] == b_kb["rows"]["rows"]
            assert b_kb["sqlite_cross_check"]["passed"]
            scaling.append({
                "student_rows": target,
                "dept_rows": 3,
                "pairs_pre": b_kb["metrics"]["join_pairs_tried"]["pre"],
                "pairs_post": b_kb["metrics"]["join_pairs_tried"]["post"],
                "rows_out": b_kb["rows"]["count"],
                "kb_exec_ms": round(next(s["timing_ms"] for s in b_kb["stages"] if s["name"] == "execute"), 3),
                "fix_exec_ms": round(next(s["timing_ms"] for s in b_fix["stages"] if s["name"] == "execute"), 3),
            })
        evidence["scaling"] = scaling
    finally:
        rt.close()

    evidence["matrix"] = matrix

    # 5. Live CLI outputs & NL / DSL evidence
    evidence["cli_samples"] = {
        "pushdown": capture_cli([JOIN_SQL]),
        "unknown_column": capture_cli([ERR_COL_SQL]),
        "ambiguous": capture_cli([ERR_AMB_SQL]),
        "nl_extra_col": capture_cli([
            "show student names and department names and marks where marks > 80",
            "--frontend", "nl",
        ]),
    }

    return evidence


if __name__ == "__main__":
    out_path = PROJECT_ROOT / "report" / "evidence.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = run_evidence()
    out_path.write_text(json.dumps(data, indent=2))
    print(f"Wrote {out_path} ({len(data['matrix'])} matrix runs, {len(data['scaling'])} scaling points)")
