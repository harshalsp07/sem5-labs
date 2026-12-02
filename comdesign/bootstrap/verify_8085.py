#!/usr/bin/env python3
"""Two-pass Intel 8085 Assembler & CPU Simulator for verifying bootstrap.asm
(and MiniC_Compiler.asm / parser.asm) using exact Sim8085 syntax.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REG8 = {"B": 0, "C": 1, "D": 2, "E": 3, "H": 4, "L": 5, "M": 6, "A": 7}
RP_B = {"B": 0, "BC": 0, "D": 1, "DE": 1, "H": 2, "HL": 2, "SP": 3}
RP_PSW = {"B": 0, "BC": 0, "D": 1, "DE": 1, "H": 2, "HL": 2, "PSW": 3}
RP_BD = {"B": 0, "BC": 0, "D": 1, "DE": 1}

SIMPLE_OPS = {
    "NOP": 0x00, "RLC": 0x07, "RRC": 0x0F, "RAL": 0x17, "RAR": 0x1F,
    "DAA": 0x27, "CMA": 0x2F, "STC": 0x37, "CMC": 0x3F, "HLT": 0x76,
    "RNZ": 0xC0, "RZ": 0xC8, "RET": 0xC9, "RNC": 0xD0, "RC": 0xD8,
    "RPO": 0xE0, "XTHL": 0xE3, "RPE": 0xE8, "PCHL": 0xE9, "XCHG": 0xEB,
    "RP": 0xF0, "DI": 0xF3, "RM": 0xF8, "SPHL": 0xF9, "EI": 0xFB,
}

ALU_REG = {
    "ADD": 0x80, "ADC": 0x88, "SUB": 0x90, "SBB": 0x98,
    "ANA": 0xA0, "XRA": 0xA8, "ORA": 0xB0, "CMP": 0xB8,
}

ALU_IMM = {
    "ADI": 0xC6, "ACI": 0xCE, "SUI": 0xD6, "SBI": 0xDE,
    "ANI": 0xE6, "XRI": 0xEE, "ORI": 0xF6, "CPI": 0xFE,
}

JUMPS = {
    "JNZ": 0xC2, "JMP": 0xC3, "JZ": 0xCA, "JNC": 0xD2,
    "JC": 0xDA, "JPO": 0xE2, "JPE": 0xEA, "JP": 0xF2, "JM": 0xFA,
}

CALLS = {
    "CNZ": 0xC4, "CZ": 0xCC, "CALL": 0xCD, "CNC": 0xD4,
    "CC": 0xDC, "CPO": 0xE4, "CPE": 0xEC, "CP": 0xF4, "CM": 0xFC,
}


def eval_expr(expr: str, sym: dict[str, int]) -> int:
    expr = expr.strip()
    # Replace hex literals like 0FFH, 2800H, 00H with Python 0x...
    def repl_hex(m: re.Match[str]) -> str:
        return str(int(m.group(1), 16))

    s = re.sub(r"\b([0-9][0-9A-Fa-f]*)[Hh]\b", repl_hex, expr)
    # Replace symbols
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+|<<|>>|[+\-*/&|^()]", s)
    out = []
    for tok in tokens:
        if tok in sym:
            out.append(str(sym[tok]))
        else:
            out.append(tok)
    return int(eval("".join(out), {"__builtins__": {}}, {}))


def strip_comment(line: str) -> str:
    in_sq = False
    for i, ch in enumerate(line):
        if ch == "'":
            in_sq = not in_sq
        elif ch == ";" and not in_sq:
            return line[:i]
    return line


def split_args(s: str) -> list[str]:
    out = []
    cur = []
    in_sq = False
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "'":
            cur.append(ch)
            if in_sq and i + 1 < len(s) and s[i + 1] == "'":
                cur.append("'")
                i += 2
                continue
            in_sq = not in_sq
        elif ch == "," and not in_sq:
            tok = "".join(cur).strip()
            if tok:
                out.append(tok)
            cur = []
        else:
            cur.append(ch)
        i += 1
    tok = "".join(cur).strip()
    if tok:
        out.append(tok)
    return out


def expand_db_bytes(arg: str, sym: dict[str, int]) -> list[int]:
    out: list[int] = []
    for item in split_args(arg):
        if len(item) >= 2 and item[0] == "'" and item[-1] == "'":
            body = item[1:-1].replace("''", "'")
            out.extend(ord(c) & 0xFF for c in body)
        else:
            out.append(eval_expr(item, sym) & 0xFF)
    return out


def parse_lines(src: str):
    items = []
    for lineno, raw in enumerate(src.splitlines(), 1):
        clean = strip_comment(raw).strip()
        if not clean:
            continue
        label = None
        if ":" in clean:
            head, tail = clean.split(":", 1)
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", head.strip()):
                label = head.strip().upper()
                clean = tail.strip()
        items.append((lineno, label, clean))
    return items


def assemble(src: str) -> tuple[dict[int, int], dict[str, int]]:
    items = parse_lines(src)
    sym: dict[str, int] = {}
    pc = 0

    # Pass 1: EQU & labels
    for lineno, label, rest in items:
        if not rest:
            if label:
                sym[label] = pc
            continue
        parts = rest.split(None, 1)
        op = parts[0].upper()
        arg = parts[1].strip() if len(parts) > 1 else ""
        if len(parts) > 1:
            subparts = arg.split(None, 1)
            if subparts[0].upper() == "EQU":
                sym[op] = eval_expr(subparts[1], sym)
                continue
        if label:
            sym[label] = pc
        if op == "ORG":
            pc = eval_expr(arg, sym)
        elif op == "DB":
            pc += len(expand_db_bytes(arg, sym))
        elif op == "DW":
            pc += 2 * len(split_args(arg))
        elif op in SIMPLE_OPS or op in ("INR", "DCR", "INX", "DCX", "DAD", "LDAX", "STAX", "PUSH", "POP", "MOV") or op in ALU_REG:
            pc += 1
        elif op in ("MVI", "IN", "OUT") or op in ALU_IMM:
            pc += 2
        elif op in ("LXI", "LDA", "STA", "LHLD", "SHLD") or op in JUMPS or op in CALLS:
            pc += 3
        else:
            raise ValueError(f"Line {lineno}: unknown opcode {op!r} in {rest!r}")

    # Pass 2: emit bytes
    mem: dict[int, int] = {}
    pc = 0
    for lineno, label, rest in items:
        if not rest:
            continue
        parts = rest.split(None, 1)
        op = parts[0].upper()
        arg = parts[1].strip() if len(parts) > 1 else ""
        if len(parts) > 1 and arg.split(None, 1)[0].upper() == "EQU":
            continue
        if op == "ORG":
            pc = eval_expr(arg, sym)
        elif op == "DB":
            for b in expand_db_bytes(arg, sym):
                mem[pc] = b
                pc += 1
        elif op == "DW":
            for a in split_args(arg):
                v = eval_expr(a, sym) & 0xFFFF
                mem[pc] = v & 0xFF
                mem[pc + 1] = (v >> 8) & 0xFF
                pc += 2
        elif op in SIMPLE_OPS:
            mem[pc] = SIMPLE_OPS[op]
            pc += 1
        elif op == "MOV":
            d, s = [x.upper() for x in split_args(arg)]
            mem[pc] = 0x40 | (REG8[d] << 3) | REG8[s]
            pc += 1
        elif op == "MVI":
            d, val = split_args(arg)
            mem[pc] = 0x06 | (REG8[d.upper()] << 3)
            mem[pc + 1] = eval_expr(val, sym) & 0xFF
            pc += 2
        elif op == "LXI":
            rp, val = split_args(arg)
            v = eval_expr(val, sym) & 0xFFFF
            mem[pc] = 0x01 | (RP_B[rp.upper()] << 4)
            mem[pc + 1] = v & 0xFF
            mem[pc + 2] = (v >> 8) & 0xFF
            pc += 3
        elif op == "INR":
            mem[pc] = 0x04 | (REG8[arg.upper()] << 3)
            pc += 1
        elif op == "DCR":
            mem[pc] = 0x05 | (REG8[arg.upper()] << 3)
            pc += 1
        elif op == "INX":
            mem[pc] = 0x03 | (RP_B[arg.upper()] << 4)
            pc += 1
        elif op == "DCX":
            mem[pc] = 0x0B | (RP_B[arg.upper()] << 4)
            pc += 1
        elif op == "DAD":
            mem[pc] = 0x09 | (RP_B[arg.upper()] << 4)
            pc += 1
        elif op == "LDAX":
            mem[pc] = 0x0A | (RP_BD[arg.upper()] << 4)
            pc += 1
        elif op == "STAX":
            mem[pc] = 0x02 | (RP_BD[arg.upper()] << 4)
            pc += 1
        elif op == "PUSH":
            mem[pc] = 0xC5 | (RP_PSW[arg.upper()] << 4)
            pc += 1
        elif op == "POP":
            mem[pc] = 0xC1 | (RP_PSW[arg.upper()] << 4)
            pc += 1
        elif op in ALU_REG:
            mem[pc] = ALU_REG[op] | REG8[arg.upper()]
            pc += 1
        elif op in ALU_IMM:
            mem[pc] = ALU_IMM[op]
            mem[pc + 1] = eval_expr(arg, sym) & 0xFF
            pc += 2
        elif op in ("LDA", "STA", "LHLD", "SHLD"):
            opc = {"LDA": 0x3A, "STA": 0x32, "LHLD": 0x2A, "SHLD": 0x22}[op]
            v = eval_expr(arg, sym) & 0xFFFF
            mem[pc] = opc
            mem[pc + 1] = v & 0xFF
            mem[pc + 2] = (v >> 8) & 0xFF
            pc += 3
        elif op in JUMPS or op in CALLS:
            opc = JUMPS[op] if op in JUMPS else CALLS[op]
            v = eval_expr(arg, sym) & 0xFFFF
            mem[pc] = opc
            mem[pc + 1] = v & 0xFF
            mem[pc + 2] = (v >> 8) & 0xFF
            pc += 3
        elif op in ("IN", "OUT"):
            mem[pc] = 0xDB if op == "IN" else 0xD3
            mem[pc + 1] = eval_expr(arg, sym) & 0xFF
            pc += 2
        else:
            raise ValueError(f"Line {lineno}: unhandled {op!r}")

    return mem, sym


class Cpu8085:
    def __init__(self, mem_bytes: dict[int, int]):
        self.mem = bytearray(65536)
        for addr, val in mem_bytes.items():
            self.mem[addr] = val
        self.a = self.b = self.c = self.d = self.e = self.h = self.l = 0
        self.sp = 0xFFFF
        self.pc = 0
        self.s = self.z = self.p = self.cy = 0
        self.halted = False

    def _set_szp(self, v: int) -> None:
        v &= 0xFF
        self.s = 1 if (v & 0x80) else 0
        self.z = 1 if v == 0 else 0
        self.p = 1 if (bin(v).count("1") % 2 == 0) else 0

    def _get_reg(self, idx: int) -> int:
        if idx == 0: return self.b
        if idx == 1: return self.c
        if idx == 2: return self.d
        if idx == 3: return self.e
        if idx == 4: return self.h
        if idx == 5: return self.l
        if idx == 6: return self.mem[(self.h << 8) | self.l]
        return self.a

    def _set_reg(self, idx: int, val: int) -> None:
        val &= 0xFF
        if idx == 0: self.b = val
        elif idx == 1: self.c = val
        elif idx == 2: self.d = val
        elif idx == 3: self.e = val
        elif idx == 4: self.h = val
        elif idx == 5: self.l = val
        elif idx == 6: self.mem[(self.h << 8) | self.l] = val
        else: self.a = val

    def _get_rp(self, rp: int) -> int:
        if rp == 0: return (self.b << 8) | self.c
        if rp == 1: return (self.d << 8) | self.e
        if rp == 2: return (self.h << 8) | self.l
        return self.sp

    def _set_rp(self, rp: int, val: int) -> None:
        val &= 0xFFFF
        if rp == 0: self.b, self.c = (val >> 8), val & 0xFF
        elif rp == 1: self.d, self.e = (val >> 8), val & 0xFF
        elif rp == 2: self.h, self.l = (val >> 8), val & 0xFF
        else: self.sp = val

    def _push(self, val: int) -> None:
        self.sp = (self.sp - 1) & 0xFFFF
        self.mem[self.sp] = (val >> 8) & 0xFF
        self.sp = (self.sp - 1) & 0xFFFF
        self.mem[self.sp] = val & 0xFF

    def _pop(self) -> int:
        lo = self.mem[self.sp]
        self.sp = (self.sp + 1) & 0xFFFF
        hi = self.mem[self.sp]
        self.sp = (self.sp + 1) & 0xFFFF
        return (hi << 8) | lo

    def _flags_byte(self) -> int:
        return (self.s << 7) | (self.z << 6) | (self.p << 2) | 0x02 | self.cy

    def _set_flags_byte(self, f: int) -> None:
        self.s = (f >> 7) & 1
        self.z = (f >> 6) & 1
        self.p = (f >> 2) & 1
        self.cy = f & 1

    def _fetch(self) -> int:
        v = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def _fetch16(self) -> int:
        lo = self._fetch()
        hi = self._fetch()
        return (hi << 8) | lo

    def _cond(self, cc: int) -> bool:
        return [not self.z, bool(self.z), not self.cy, bool(self.cy),
                not self.p, bool(self.p), not self.s, bool(self.s)][cc]

    def run(self, start_pc: int, max_steps: int = 500000) -> int:
        self.pc = start_pc
        self.halted = False
        steps = 0
        while not self.halted and steps < max_steps:
            steps += 1
            op = self._fetch()
            if op == 0x00:
                pass
            elif op == 0x76:
                self.halted = True
            elif (op & 0xC0) == 0x40:
                self._set_reg((op >> 3) & 7, self._get_reg(op & 7))
            elif (op & 0xC7) == 0x06:
                self._set_reg((op >> 3) & 7, self._fetch())
            elif (op & 0xCF) == 0x01:
                self._set_rp((op >> 4) & 3, self._fetch16())
            elif (op & 0xC7) == 0x04:
                r = (op >> 3) & 7
                v = (self._get_reg(r) + 1) & 0xFF
                self._set_reg(r, v); self._set_szp(v)
            elif (op & 0xC7) == 0x05:
                r = (op >> 3) & 7
                v = (self._get_reg(r) - 1) & 0xFF
                self._set_reg(r, v); self._set_szp(v)
            elif (op & 0xCF) == 0x03:
                rp = (op >> 4) & 3
                self._set_rp(rp, self._get_rp(rp) + 1)
            elif (op & 0xCF) == 0x0B:
                rp = (op >> 4) & 3
                self._set_rp(rp, self._get_rp(rp) - 1)
            elif (op & 0xCF) == 0x09:
                rp = (op >> 4) & 3
                res = self._get_rp(2) + self._get_rp(rp)
                self.cy = 1 if res > 0xFFFF else 0
                self._set_rp(2, res)
            elif op == 0x0A:
                self.a = self.mem[self._get_rp(0)]
            elif op == 0x1A:
                self.a = self.mem[self._get_rp(1)]
            elif op == 0x02:
                self.mem[self._get_rp(0)] = self.a
            elif op == 0x12:
                self.mem[self._get_rp(1)] = self.a
            elif op == 0x3A:
                self.a = self.mem[self._fetch16()]
            elif op == 0x32:
                self.mem[self._fetch16()] = self.a
            elif op == 0x2A:
                a = self._fetch16()
                self.l, self.h = self.mem[a], self.mem[(a + 1) & 0xFFFF]
            elif op == 0x22:
                a = self._fetch16()
                self.mem[a], self.mem[(a + 1) & 0xFFFF] = self.l, self.h
            elif op == 0xEB:
                self.d, self.h = self.h, self.d
                self.e, self.l = self.l, self.e
            elif op == 0xE3:
                lo, hi = self.mem[self.sp], self.mem[(self.sp + 1) & 0xFFFF]
                self.mem[self.sp], self.mem[(self.sp + 1) & 0xFFFF] = self.l, self.h
                self.l, self.h = lo, hi
            elif op == 0xE9:
                self.pc = (self.h << 8) | self.l
            elif op == 0xF9:
                self.sp = (self.h << 8) | self.l
            elif op == 0x07:
                c = (self.a >> 7) & 1; self.a = ((self.a << 1) | c) & 0xFF; self.cy = c
            elif op == 0x0F:
                c = self.a & 1; self.a = ((self.a >> 1) | (c << 7)) & 0xFF; self.cy = c
            elif op == 0x17:
                c = (self.a >> 7) & 1; self.a = ((self.a << 1) | self.cy) & 0xFF; self.cy = c
            elif op == 0x1F:
                c = self.a & 1; self.a = ((self.a >> 1) | (self.cy << 7)) & 0xFF; self.cy = c
            elif op == 0x2F:
                self.a ^= 0xFF
            elif op == 0x37:
                self.cy = 1
            elif op == 0x3F:
                self.cy ^= 1
            elif 0x80 <= op <= 0xBF or op in (0xC6, 0xCE, 0xD6, 0xDE, 0xE6, 0xEE, 0xF6, 0xFE):
                if op >= 0xC0:
                    kind = (op >> 3) & 7
                    val = self._fetch()
                else:
                    kind = (op >> 3) & 7
                    val = self._get_reg(op & 7)
                if kind == 0:
                    r = self.a + val; self.cy = int(r > 0xFF); self.a = r & 0xFF; self._set_szp(self.a)
                elif kind == 1:
                    r = self.a + val + self.cy; self.cy = int(r > 0xFF); self.a = r & 0xFF; self._set_szp(self.a)
                elif kind == 2:
                    r = self.a - val; self.cy = int(self.a < val); self.a = r & 0xFF; self._set_szp(self.a)
                elif kind == 3:
                    r = self.a - val - self.cy; self.cy = int(self.a < (val + self.cy)); self.a = r & 0xFF; self._set_szp(self.a)
                elif kind == 4:
                    self.a &= val; self.cy = 0; self._set_szp(self.a)
                elif kind == 5:
                    self.a ^= val; self.cy = 0; self._set_szp(self.a)
                elif kind == 6:
                    self.a |= val; self.cy = 0; self._set_szp(self.a)
                elif kind == 7:
                    r = self.a - val; self.cy = int(self.a < val); self._set_szp(r & 0xFF)
            elif op == 0xC3:
                self.pc = self._fetch16()
            elif (op & 0xC7) == 0xC2:
                addr = self._fetch16()
                if self._cond((op >> 3) & 7): self.pc = addr
            elif op == 0xCD:
                addr = self._fetch16(); self._push(self.pc); self.pc = addr
            elif (op & 0xC7) == 0xC4:
                addr = self._fetch16()
                if self._cond((op >> 3) & 7): self._push(self.pc); self.pc = addr
            elif op == 0xC9:
                self.pc = self._pop()
            elif (op & 0xC7) == 0xC0:
                if self._cond((op >> 3) & 7): self.pc = self._pop()
            elif (op & 0xCF) == 0xC5:
                rp = (op >> 4) & 3
                v = ((self.a << 8) | self._flags_byte()) if rp == 3 else self._get_rp(rp)
                self._push(v)
            elif (op & 0xCF) == 0xC1:
                rp = (op >> 4) & 3
                v = self._pop()
                if rp == 3:
                    self.a = (v >> 8) & 0xFF
                    self._set_flags_byte(v & 0xFF)
                else:
                    self._set_rp(rp, v)
            else:
                raise RuntimeError(f"Unsupported opcode 0x{op:02X} at PC=0x{self.pc-1:04X}")
        if not self.halted:
            raise RuntimeError(f"8085 did not halt within {max_steps} steps (PC=0x{self.pc:04X})")
        return steps


def read_q88(mem: bytearray, addr: int) -> float:
    raw = mem[addr] | (mem[addr + 1] << 8)
    if raw & 0x8000:
        raw -= 0x10000
    return raw / 256.0


def read_cstr(mem: bytearray, addr: int) -> str:
    out = []
    while mem[addr] != 0 and len(out) < 512:
        out.append(chr(mem[addr]))
        addr += 1
    return "".join(out)


def verify_bootstrap_asm(asm_path: Path) -> None:
    src = asm_path.read_text()
    mem, sym = assemble(src)
    print(f"[8085] Assembled {asm_path.name}: {len(mem)} bytes, entry START=0x{sym['START']:04X}")

    def run_case(name: str, program_text: str | None, expected_lines: list[str], expected_vars: list[tuple[int, float]], expect_ok: int = 1):
        cpu = Cpu8085(mem)
        if program_text is not None:
            raw = program_text.encode("ascii") + b"\x00"
            for i, b in enumerate(raw):
                cpu.mem[0x2000 + i] = b
        c_steps = cpu.run(sym["START"])
        comp_ok = cpu.mem[sym["COMP_OK"]]
        err_code = cpu.mem[sym["ERR_CODE"]]
        assert comp_ok == expect_ok, f"{name}: COMP_OK={comp_ok}, ERR_CODE={err_code}"
        if expect_ok == 0:
            print(f"[PASS] 8085 {name}: rejected cleanly (COMP_OK=0, ERR_CODE={err_code}, compile_steps={c_steps})")
            return
        e_steps = cpu.run(0x2800)
        out_str = read_cstr(cpu.mem, 0x3A00)
        actual_lines = [ln for ln in out_str.splitlines() if ln != ""]
        assert actual_lines == expected_lines, f"{name}: output {actual_lines!r} != {expected_lines!r}"
        for idx, exp_val in expected_vars:
            got = read_q88(cpu.mem, 0x3800 + idx * 2)
            assert abs(got - exp_val) < 0.02, f"{name}: var[{idx}]={got} != {exp_val}"
        print(f"[PASS] 8085 {name}: compile={c_steps} steps, exec={e_steps} steps, out={actual_lines}")

    # Test 1: Built-in embedded demo (double + int promotion + while + if/else + print)
    run_case(
        "embedded_demo",
        None,
        ["19.53", "6"],
        [(0, 3.0), (1, 2.5), (2, 3.125), (3, 19.53125), (4, 4.0), (5, 6.0)],
    )

    # Test 2: Reference MiniC sample1 + print (backward compat + negative result + print)
    run_case(
        "sample1_with_print",
        "int a;\nint b = 5;\nint c = a * b + 3;\nint d;\nd = c - b * 2;\nprint(d);\n",
        ["-7"],
        [(0, 0.0), (1, 5.0), (2, 3.0), (3, -7.0)],
    )

    # Test 3: Mixed double/int division, parentheses, else branch taken
    run_case(
        "double_div_else",
        "double x = 15.5;\ndouble y = 2.0;\ndouble z = (x - 3.5) / y;\nprint(z);\nif (z < 5) {\n  print(11);\n} else {\n  print(99);\n}\n",
        ["6.00", "99"],
        [(0, 15.5), (1, 2.0), (2, 6.0)],
    )

    # Test 4: Undeclared variable error caught cleanly
    run_case(
        "undeclared_error",
        "int a = 5;\nz = a + 1;\n",
        [],
        [],
        expect_ok=0,
    )

    # Test 5: Double while loop, equality ==, and unary minus
    run_case(
        "double_loop_eq_neg",
        "double x = 2.0;\nwhile (x > 0.5) {\n  print(x);\n  x = x - 0.5;\n}\nint k = -3;\nif (k == -3) {\n  print(k);\n}\n",
        ["2.00", "1.50", "1.00", "-3"],
        [(0, 0.5), (1, -3.0)],
    )


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "bootstrap.asm"
    verify_bootstrap_asm(p)
