#!/usr/bin/env python3
"""Collect live metrics and traces from minicc and bootstrap.asm for the Bootstrap Report."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMDESIGN = ROOT.parent
sys.path.insert(0, str(ROOT))

import verify_8085 as v85  # noqa: E402


def count_loc(paths: list[Path]) -> int:
    total = 0
    for p in paths:
        if p.exists():
            total += len(p.read_text().splitlines())
    return total


def run_minicc(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(ROOT / "minicc"), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )


def parse_tac_count(output: str) -> int:
    m = re.search(r"tac_ops=(\d+)", output)
    return int(m.group(1)) if m else 0


def parse_fold_count(output: str) -> int:
    m = re.search(r"folds=(\d+)", output)
    return int(m.group(1)) if m else 0


def parse_sym_count(output: str) -> int:
    m = re.search(r"symbols=(\d+)", output)
    return int(m.group(1)) if m else 0


def parse_token_count(output: str) -> int:
    m = re.search(r"Total Tokens:\s*(\d+)", output)
    return int(m.group(1)) if m else 0


def collect_minicc_runs() -> list[dict]:
    cases = [
        ("sample1_base", ROOT / "tests/sample1_base.mc", False),
        ("test_double_math", ROOT / "tests/test_double_math.mc", False),
        ("test_control_flow", ROOT / "tests/test_control_flow.mc", False),
        ("test_newton_sqrt", ROOT / "tests/test_newton_sqrt.mc", False),
        ("test_bootstrap_vm", ROOT / "tests/test_bootstrap_vm.mc", False),
        ("parser_sample1", COMDESIGN / "parser/sample1.mc", False),
        ("parser_sample2", COMDESIGN / "parser/sample2.mc", False),
        ("parser_sample3", COMDESIGN / "parser/sample3.mc", False),
        ("test_errors", ROOT / "tests/test_errors.mc", True),
    ]
    rows = []
    for name, path, expect_err in cases:
        res_opt = run_minicc(["--tokens", "--ir", str(path)])
        res_no = run_minicc(["--no-opt", "--ir", str(path)])
        res_out = run_minicc(["--run-only", str(path)])
        c_tmp = f"/tmp/minicc_metric_{name}.c"
        c_loc = 0
        if not expect_err:
            run_minicc(["--emit-c", c_tmp, str(path)])
            if Path(c_tmp).exists():
                c_loc = len(Path(c_tmp).read_text().splitlines())
                Path(c_tmp).unlink(missing_ok=True)
        rows.append(
            {
                "name": name,
                "path": str(path.relative_to(COMDESIGN)),
                "expect_err": expect_err,
                "exit_code": res_opt.returncode,
                "tokens": parse_token_count(res_opt.stdout),
                "symbols": parse_sym_count(res_opt.stdout),
                "tac_opt": parse_tac_count(res_opt.stdout),
                "tac_noopt": parse_tac_count(res_no.stdout),
                "folds": parse_fold_count(res_opt.stdout),
                "c99_loc": c_loc,
                "stdout": res_out.stdout.strip().splitlines() if not expect_err else [],
                "stderr": res_opt.stderr.strip().splitlines(),
            }
        )
    return rows


def collect_8085_runs() -> dict:
    src = (ROOT / "bootstrap.asm").read_text()
    mem, sym = v85.assemble(src)
    cases = [
        ("embedded_demo", None, 6),
        ("sample1_with_print", "int a;\nint b = 5;\nint c = a * b + 3;\nint d;\nd = c - b * 2;\nprint(d);\n", 4),
        ("double_div_else", "double x = 15.5;\ndouble y = 2.0;\ndouble z = (x - 3.5) / y;\nprint(z);\nif (z < 5) {\n  print(11);\n} else {\n  print(99);\n}\n", 3),
        ("double_loop_eq_neg", "double x = 2.0;\nwhile (x > 0.5) {\n  print(x);\n  x = x - 0.5;\n}\nint k = -3;\nif (k == -3) {\n  print(k);\n}\n", 2),
        ("undeclared_error", "int a = 5;\nz = a + 1;\n", 1),
    ]
    out_cases = []
    demo_details = {}
    for name, text, nvars in cases:
        cpu = v85.Cpu8085(mem)
        if text is not None:
            raw = text.encode("ascii") + b"\x00"
            for i, b in enumerate(raw):
                cpu.mem[0x2000 + i] = b
        c_steps = cpu.run(sym["START"])
        comp_ok = cpu.mem[sym["COMP_OK"]]
        err_code = cpu.mem[sym["ERR_CODE"]]
        out_len = cpu.mem[sym["OUT_LEN"]] | (cpu.mem[sym["OUT_LEN"] + 1] << 8)
        tok_cnt = cpu.mem[sym["TOK_CNT"]]
        sym_cnt = cpu.mem[sym["SYM_CNT"]]
        e_steps = 0
        out_lines: list[str] = []
        var_vals: list[dict] = []
        if comp_ok == 1:
            e_steps = cpu.run(0x2800)
            out_lines = [ln for ln in v85.read_cstr(cpu.mem, 0x3A00).splitlines() if ln != ""]
            for idx in range(nvars):
                addr = 0x3800 + idx * 2
                lo, hi = cpu.mem[addr], cpu.mem[addr + 1]
                saddr = 0x3000 + idx * 12
                sname = v85.read_cstr(cpu.mem, saddr)
                stype = cpu.mem[saddr + 9]
                var_vals.append(
                    {
                        "name": sname,
                        "type_hex": f"{stype:02X}H",
                        "type_name": "double" if stype == 0x0E else "int",
                        "addr": f"{addr:04X}H",
                        "bytes": f"{lo:02X} {hi:02X}",
                        "q88": round(v85.read_q88(cpu.mem, addr), 5),
                    }
                )
        entry = {
            "name": name,
            "comp_ok": comp_ok,
            "err_code": err_code,
            "tok_cnt": tok_cnt,
            "sym_cnt": sym_cnt,
            "out_len": out_len,
            "user_code_bytes": max(0, out_len - 467),
            "compile_steps": c_steps,
            "exec_steps": e_steps,
            "output": out_lines,
            "vars": var_vals,
        }
        out_cases.append(entry)
        if name == "embedded_demo":
            toks = []
            for i in range(min(16, tok_cnt)):
                taddr = 0x3C00 + i * 2
                toks.append(f"{cpu.mem[taddr]:02X} {cpu.mem[taddr+1]:02X}")
            demo_details = {
                "token_dump_first16": toks,
                "vars": var_vals,
                "output": out_lines,
            }
    return {
        "asm_bytes": len(mem),
        "entry_start": f"{sym['START']:04X}H",
        "code_strt": f"{sym['CODE_STRT']:04X}H",
        "preamble_bytes": 467,
        "cases": out_cases,
        "embedded_demo": demo_details,
    }


def main() -> None:
    src_sample_noopt = run_minicc(["--no-opt", "--ir", str(ROOT / "tests/test_double_math.mc")]).stdout
    src_sample_opt = run_minicc(["--ir", str(ROOT / "tests/test_double_math.mc")]).stdout

    data = {
        "inventory": {
            "lexer_flex_loc": count_loc([COMDESIGN / "Lexer/lexer.l"]),
            "lexer_asm_loc": count_loc([COMDESIGN / "Lexer/lexer.asm"]),
            "parser_flex_bison_loc": count_loc([COMDESIGN / "parser/parser.l", COMDESIGN / "parser/parser.y"]),
            "parser_asm_loc": count_loc([COMDESIGN / "parser/parser.asm", COMDESIGN / "parser/table_parser.asm"]),
            "bootstrap_c_loc": count_loc([
                ROOT / "ast.h",
                ROOT / "bootstrap.l",
                ROOT / "bootstrap.y",
                ROOT / "sema.c",
                ROOT / "ir_vm.c",
                ROOT / "codegen.c",
                ROOT / "main.c",
            ]),
            "bootstrap_asm_loc": count_loc([ROOT / "bootstrap.asm"]),
            "bootstrap_test_files": len(list((ROOT / "tests").glob("*.mc"))),
        },
        "minicc_runs": collect_minicc_runs(),
        "i8085": collect_8085_runs(),
        "double_math_ir_noopt": src_sample_noopt,
        "double_math_ir_opt": src_sample_opt,
    }

    out_path = Path(__file__).parent / "bootstrap_evidence.json"
    out_path.write_text(json.dumps(data, indent=2))
    print(f"Wrote {out_path} ({len(data['minicc_runs'])} C99 runs, {len(data['i8085']['cases'])} 8085 runs)")


if __name__ == "__main__":
    main()
