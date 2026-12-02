#!/usr/bin/env python3
"""Two-pass Intel 8085 Assembler, CPU Simulator, Disassembler & Verification Suite
for Bootstrapping/bootstrap_compiler.asm (strictly verified with Sim8085 rules).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REG8 = {"B": 0, "C": 1, "D": 2, "E": 3, "H": 4, "L": 5, "M": 6, "A": 7}
REG8_NAMES = ["B", "C", "D", "E", "H", "L", "M", "A"]
RP_B = {"B": 0, "BC": 0, "D": 1, "DE": 1, "H": 2, "HL": 2, "SP": 3}
RP_B_NAMES = ["B", "D", "H", "SP"]
RP_PSW = {"B": 0, "BC": 0, "D": 1, "DE": 1, "H": 2, "HL": 2, "PSW": 3}
RP_PSW_NAMES = ["B", "D", "H", "PSW"]
RP_BD = {"B": 0, "BC": 0, "D": 1, "DE": 1}

SIMPLE_OPS = {
    "NOP": 0x00, "RLC": 0x07, "RRC": 0x0F, "RAL": 0x17, "RAR": 0x1F,
    "DAA": 0x27, "CMA": 0x2F, "STC": 0x37, "CMC": 0x3F, "HLT": 0x76,
    "RNZ": 0xC0, "RZ": 0xC8, "RET": 0xC9, "RNC": 0xD0, "RC": 0xD8,
    "RPO": 0xE0, "XTHL": 0xE3, "RPE": 0xE8, "PCHL": 0xE9, "XCHG": 0xEB,
    "RP": 0xF0, "DI": 0xF3, "RM": 0xF8, "SPHL": 0xF9, "EI": 0xFB,
}
SIMPLE_REV = {v: k for k, v in SIMPLE_OPS.items()}

ALU_REG = {
    "ADD": 0x80, "ADC": 0x88, "SUB": 0x90, "SBB": 0x98,
    "ANA": 0xA0, "XRA": 0xA8, "ORA": 0xB0, "CMP": 0xB8,
}
ALU_REG_LIST = ["ADD", "ADC", "SUB", "SBB", "ANA", "XRA", "ORA", "CMP"]

ALU_IMM = {
    "ADI": 0xC6, "ACI": 0xCE, "SUI": 0xD6, "SBI": 0xDE,
    "ANI": 0xE6, "XRI": 0xEE, "ORI": 0xF6, "CPI": 0xFE,
}
ALU_IMM_REV = {v: k for k, v in ALU_IMM.items()}

JUMPS = {
    "JNZ": 0xC2, "JMP": 0xC3, "JZ": 0xCA, "JNC": 0xD2,
    "JC": 0xDA, "JPO": 0xE2, "JPE": 0xEA, "JP": 0xF2, "JM": 0xFA,
}
JUMPS_REV = {v: k for k, v in JUMPS.items()}

CALLS = {
    "CNZ": 0xC4, "CZ": 0xCC, "CALL": 0xCD, "CNC": 0xD4,
    "CC": 0xDC, "CPO": 0xE4, "CPE": 0xEC, "CP": 0xF4, "CM": 0xFC,
}
CALLS_REV = {v: k for k, v in CALLS.items()}

TOKEN_NAMES = {
    0x00: "TOK_EOF", 0x01: "TOK_INT", 0x02: "TOK_IDENT", 0x03: "TOK_NUM",
    0x04: "TOK_PLUS", 0x05: "TOK_MINUS", 0x06: "TOK_STAR", 0x07: "TOK_SLASH",
    0x08: "TOK_EQUAL", 0x09: "TOK_SEMI", 0xFE: "TOK_ERR",
}


def eval_expr(expr: str, sym: dict[str, int]) -> int:
    expr = expr.strip()

    def repl_hex(m: re.Match[str]) -> str:
        return str(int(m.group(1), 16))

    s = re.sub(r"\b([0-9][0-9A-Fa-f]*)[Hh]\b", repl_hex, expr)
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+|<<|>>|[+\-*/&|^()]", s)
    out = []
    for tok in tokens:
        if tok.upper() in sym:
            out.append(str(sym[tok.upper()]))
        elif tok in sym:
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
        elif (
            op in SIMPLE_OPS
            or op in ("INR", "DCR", "INX", "DCX", "DAD", "LDAX", "STAX", "PUSH", "POP", "MOV")
            or op in ALU_REG
        ):
            pc += 1
        elif op in ("MVI", "IN", "OUT") or op in ALU_IMM:
            pc += 2
        elif op in ("LXI", "LDA", "STA", "LHLD", "SHLD") or op in JUMPS or op in CALLS:
            pc += 3
        else:
            raise ValueError(f"Line {lineno}: unknown opcode {op!r} in {rest!r}")

    mem: dict[int, int] = {}
    pc = 0

    def emit(b: int, lineno: int) -> None:
        nonlocal pc
        if pc in mem:
            raise ValueError(f"Line {lineno}: address overlap at 0x{pc:04X}")
        mem[pc] = b & 0xFF
        pc += 1

    for lineno, _label, rest in items:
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
                emit(b, lineno)
        elif op == "DW":
            for a in split_args(arg):
                v = eval_expr(a, sym) & 0xFFFF
                emit(v & 0xFF, lineno)
                emit((v >> 8) & 0xFF, lineno)
        elif op in SIMPLE_OPS:
            emit(SIMPLE_OPS[op], lineno)
        elif op == "MOV":
            d, s = [x.upper() for x in split_args(arg)]
            emit(0x40 | (REG8[d] << 3) | REG8[s], lineno)
        elif op == "MVI":
            d, val = split_args(arg)
            emit(0x06 | (REG8[d.upper()] << 3), lineno)
            emit(eval_expr(val, sym), lineno)
        elif op == "LXI":
            rp, val = split_args(arg)
            v = eval_expr(val, sym) & 0xFFFF
            emit(0x01 | (RP_B[rp.upper()] << 4), lineno)
            emit(v & 0xFF, lineno)
            emit((v >> 8) & 0xFF, lineno)
        elif op == "INR":
            emit(0x04 | (REG8[arg.upper()] << 3), lineno)
        elif op == "DCR":
            emit(0x05 | (REG8[arg.upper()] << 3), lineno)
        elif op == "INX":
            emit(0x03 | (RP_B[arg.upper()] << 4), lineno)
        elif op == "DCX":
            emit(0x0B | (RP_B[arg.upper()] << 4), lineno)
        elif op == "DAD":
            emit(0x09 | (RP_B[arg.upper()] << 4), lineno)
        elif op == "LDAX":
            emit(0x0A | (RP_BD[arg.upper()] << 4), lineno)
        elif op == "STAX":
            emit(0x02 | (RP_BD[arg.upper()] << 4), lineno)
        elif op == "PUSH":
            emit(0xC5 | (RP_PSW[arg.upper()] << 4), lineno)
        elif op == "POP":
            emit(0xC1 | (RP_PSW[arg.upper()] << 4), lineno)
        elif op in ALU_REG:
            emit(ALU_REG[op] | REG8[arg.upper()], lineno)
        elif op in ALU_IMM:
            emit(ALU_IMM[op], lineno)
            emit(eval_expr(arg, sym), lineno)
        elif op in ("LDA", "STA", "LHLD", "SHLD"):
            opc = {"LDA": 0x3A, "STA": 0x32, "LHLD": 0x2A, "SHLD": 0x22}[op]
            v = eval_expr(arg, sym) & 0xFFFF
            emit(opc, lineno)
            emit(v & 0xFF, lineno)
            emit((v >> 8) & 0xFF, lineno)
        elif op in JUMPS or op in CALLS:
            opc = JUMPS[op] if op in JUMPS else CALLS[op]
            v = eval_expr(arg, sym) & 0xFFFF
            emit(opc, lineno)
            emit(v & 0xFF, lineno)
            emit((v >> 8) & 0xFF, lineno)
        elif op in ("IN", "OUT"):
            emit(0xDB if op == "IN" else 0xD3, lineno)
            emit(eval_expr(arg, sym), lineno)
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


def disassemble_8085(mem: bytearray, start: int, length: int) -> list[dict[str, str]]:
    """Disassembles generated 8085 machine code bytes at [start, start+length)."""
    rows = []
    pc = start
    end = start + length
    while pc < end:
        addr = pc
        op = mem[pc]
        raw = [op]
        mnem = f"DB {op:02X}H"
        if op in SIMPLE_REV:
            mnem = SIMPLE_REV[op]
            pc += 1
        elif (op & 0xC0) == 0x40 and op != 0x76:
            mnem = f"MOV {REG8_NAMES[(op >> 3) & 7]}, {REG8_NAMES[op & 7]}"
            pc += 1
        elif (op & 0xC7) == 0x06:
            imm = mem[pc + 1]
            raw.append(imm)
            mnem = f"MVI {REG8_NAMES[(op >> 3) & 7]}, {imm:02X}H"
            pc += 2
        elif (op & 0xC7) == 0x04:
            mnem = f"INR {REG8_NAMES[(op >> 3) & 7]}"
            pc += 1
        elif (op & 0xC7) == 0x05:
            mnem = f"DCR {REG8_NAMES[(op >> 3) & 7]}"
            pc += 1
        elif 0x80 <= op <= 0xBF:
            mnem = f"{ALU_REG_LIST[(op >> 3) & 7]} {REG8_NAMES[op & 7]}"
            pc += 1
        elif op in ALU_IMM_REV:
            imm = mem[pc + 1]
            raw.append(imm)
            mnem = f"{ALU_IMM_REV[op]} {imm:02X}H"
            pc += 2
        elif op in (0x3A, 0x32, 0x2A, 0x22):
            lo, hi = mem[pc + 1], mem[pc + 2]
            raw.extend([lo, hi])
            name = {0x3A: "LDA", 0x32: "STA", 0x2A: "LHLD", 0x22: "SHLD"}[op]
            mnem = f"{name} {(hi << 8) | lo:04X}H"
            pc += 3
        elif op in JUMPS_REV or op in CALLS_REV:
            lo, hi = mem[pc + 1], mem[pc + 2]
            raw.extend([lo, hi])
            name = JUMPS_REV[op] if op in JUMPS_REV else CALLS_REV[op]
            mnem = f"{name} {(hi << 8) | lo:04X}H"
            pc += 3
        elif (op & 0xCF) == 0xC5:
            mnem = f"PUSH {RP_PSW_NAMES[(op >> 4) & 3]}"
            pc += 1
        elif (op & 0xCF) == 0xC1:
            mnem = f"POP {RP_PSW_NAMES[(op >> 4) & 3]}"
            pc += 1
        elif (op & 0xCF) == 0x01:
            lo, hi = mem[pc + 1], mem[pc + 2]
            raw.extend([lo, hi])
            mnem = f"LXI {RP_B_NAMES[(op >> 4) & 3]}, {(hi << 8) | lo:04X}H"
            pc += 3
        else:
            pc += 1
        rows.append({
            "addr": f"{addr:04X}H",
            "hex": " ".join(f"{b:02X}" for b in raw),
            "asm": mnem,
        })
    return rows


def read_cstr(mem: bytearray, addr: int) -> str:
    out = []
    while mem[addr] != 0 and len(out) < 1024:
        out.append(chr(mem[addr]))
        addr += 1
    return "".join(out)


def read_u16(mem: bytearray, addr: int) -> int:
    return mem[addr] | (mem[addr + 1] << 8)


def load_program(cpu: Cpu8085, program_text: str) -> None:
    raw = program_text.encode("ascii") + b"\x00"
    assert len(raw) <= 0x0800
    for i, b in enumerate(raw):
        cpu.mem[0x2000 + i] = b


def read_tokens(cpu: Cpu8085, sym: dict[str, int]) -> list[tuple[int, int, int, str]]:
    cnt = cpu.mem[sym["TOK_CNT"]]
    out = []
    for i in range(cnt + 1):
        t = cpu.mem[0x2800 + 2 * i]
        v = cpu.mem[0x2801 + 2 * i]
        ln = cpu.mem[0x3000 + i]
        out.append((t, v, ln, TOKEN_NAMES.get(t, f"UNK_{t:02X}")))
        if t == 0:
            break
    return out


def read_symbols(cpu: Cpu8085, sym: dict[str, int]) -> list[dict[str, object]]:
    cnt = cpu.mem[sym["SYM_CNT"]]
    res = []
    for i in range(cnt):
        base = 0x3600 + 12 * i
        name = read_cstr(cpu.mem, base)
        addr = read_u16(cpu.mem, base + 9)
        flag = cpu.mem[base + 11]
        val = cpu.mem[addr]
        res.append({
            "name": name,
            "addr": addr,
            "addr_hex": f"{addr:04X}H",
            "flag": flag,
            "val": val,
            "val_hex": f"{val:02X}H",
        })
    return res


def run_suite(asm_path: Path, lexer_path: Path, export_dir: Path | None = None) -> None:
    src = asm_path.read_text()
    mem, sym = assemble(src)
    # Sanity check critical mailbox EQUs match RT_SEED hardcoded target addresses
    assert sym["RUNTIME_ERR"] == 0x7F42
    assert sym["EXEC_MODE"] == 0x7F40

    code_addrs = [a for a in mem if a >= 0x4000]
    comp_start = min(code_addrs)
    comp_end = max(code_addrs) + 1
    comp_bytes = len(code_addrs)
    src_addrs = [a for a in mem if 0x2000 <= a < 0x2800]

    print(
        f"[ASM] {asm_path.name}: total={len(mem)}B | src={len(src_addrs)}B @ 2000H | "
        f"compiler={comp_bytes}B ({comp_start:04X}H..{comp_end-1:04X}H)"
    )

    # Load Lexer/lexer.asm (patching the trailing 'q' typo at end of SRC_DATA DB) for compatibility checks
    lex_src = lexer_path.read_text().replace("00Hq", "00H")
    lex_mem, lex_sym = assemble(lex_src)

    def exec_case(
        name: str,
        prog: str | None,
        expect_parse_ok: int,
        expect_exec_ok: int,
        expected_vars: dict[str, int],
        expected_out_lines: list[str] | None = None,
        expect_err_kind: int = 0,
        expect_err_line: int | None = None,
    ) -> tuple[Cpu8085, int]:
        cpu = Cpu8085(mem)
        if prog is not None:
            load_program(cpu, prog)
        steps = cpu.run(sym["START"])
        parse_ok = cpu.mem[sym["PARSE_OK"]]
        exec_ok = cpu.mem[sym["EXEC_OK"]]
        err_kind = cpu.mem[sym["ERR_KIND"]]
        err_line = cpu.mem[sym["ERR_LINE"]]
        tok_cnt = cpu.mem[sym["TOK_CNT"]]
        stmt_cnt = cpu.mem[sym["STMT_CNT"]]
        node_cnt = cpu.mem[sym["NODE_CNT"]]
        code_len = read_u16(cpu.mem, sym["CODE_LEN"])
        out_str = read_cstr(cpu.mem, 0x7000)

        assert parse_ok == expect_parse_ok, f"{name}: PARSE_OK={parse_ok} != {expect_parse_ok}"
        assert exec_ok == expect_exec_ok, f"{name}: EXEC_OK={exec_ok} != {expect_exec_ok}"
        assert err_kind == expect_err_kind, f"{name}: ERR_KIND={err_kind} != {expect_err_kind}"
        if expect_err_line is not None:
            assert err_line == expect_err_line, f"{name}: ERR_LINE={err_line} != {expect_err_line}"

        if expect_parse_ok == 1:
            syms = read_symbols(cpu, sym)
            got_vars = {s["name"]: s["val"] for s in syms}
            assert got_vars == expected_vars, f"{name}: vars={got_vars} != {expected_vars}"
            if expected_out_lines is not None:
                actual_lines = out_str.splitlines()
                assert actual_lines == expected_out_lines, f"{name}: out={actual_lines!r} != {expected_out_lines!r}"
            print(
                f"[PASS] {name:<24} steps={steps:<5} tok={tok_cnt:<2} stmt={stmt_cnt:<2} "
                f"node={node_cnt:<2} bin={code_len:<3}B vars={got_vars}"
            )
        else:
            print(
                f"[PASS] {name:<24} rejected cleanly: err_kind={err_kind} err_line={err_line} "
                f"out={out_str!r}"
            )
        return cpu, steps

    # T1: Embedded Sample 1 + Standalone Re-run check
    cpu_s1, steps_s1 = exec_case(
        "T1_embedded_sample1",
        None,
        1, 1,
        {"a": 0, "b": 5, "c": 3, "d": 249},
        ["a = 0 (00H)", "b = 5 (05H)", "c = 3 (03H)", "d = 249 (F9H)"],
    )
    # Poison RAM at 3800H..3803H and re-run ONLY the compiled binary at 3A00H!
    for i in range(4):
        cpu_s1.mem[0x3800 + i] = 0xAA
    standalone_steps = cpu_s1.run(0x3A00)
    assert [cpu_s1.mem[0x3800 + i] for i in range(4)] == [0, 5, 3, 249]
    print(f"[PASS] T1b_standalone_3A00H     steps={standalone_steps:<5} recomputed 3800H..3803H = [0, 5, 3, 249]")

    # T2: Sample 2 (Lexer/sample2.mc)
    s2 = Path(lexer_path.parent / "sample2.mc").read_text()
    exec_case(
        "T2_sample2_div_multi",
        s2,
        1, 1,
        {"x": 120, "y": 24, "z": 20},
        ["x = 120 (78H)", "y = 24 (18H)", "z = 20 (14H)"],
    )

    # T3: Sample 3 (Lexer/sample3.mc)
    s3 = Path(lexer_path.parent / "sample3.mc").read_text()
    exec_case(
        "T3_sample3_reassign",
        s3,
        1, 1,
        {"a": 45, "b": 25},
        ["a = 45 (2DH)", "b = 25 (19H)"],
    )

    # T4: Multi-character identifier disambiguation (same first letter 'a')
    exec_case(
        "T4_multichar_idents",
        "int alpha = 7;\nint area = alpha * 3;\nint a = area - alpha;\n",
        1, 1,
        {"alpha": 7, "area": 21, "a": 14},
    )

    # T5: Precedence and strict left-associativity for - and /
    exec_case(
        "T5_prec_left_assoc",
        "int r = 20 - 5 - 3;\nint q = 24 / 3 / 2;\nint p = 2 + 3 * 4 - 8 / 2;\n",
        1, 1,
        {"r": 12, "q": 4, "p": 10},
    )

    # T6: Zero multiplier, 8-bit overflow wraparound, underflow wraparound
    exec_case(
        "T6_zero_and_wraparound",
        "int z = 0 * 9 + 7 * 0;\nint w = 250 + 10;\nint u = 3 - 10;\n",
        1, 1,
        {"z": 0, "w": 4, "u": 249},
    )

    # T7: '$' sentinel & long >8 char identifier truncation
    exec_case(
        "T7_dollar_and_long_id",
        "# hash comment\nint verylongname1 = 42;\nint other = verylongname1 + 8;\n$",
        1, 1,
        {"verylong": 42, "other": 50},
    )

    # T8: Phase-A Byte-for-Byte Token Stream Compatibility with Lexer/lexer.asm
    for label, sample_path in [
        ("sample1", lexer_path.parent / "sample1.mc"),
        ("sample2", lexer_path.parent / "sample2.mc"),
        ("sample3", lexer_path.parent / "sample3.mc"),
    ]:
        txt = sample_path.read_text()
        cpu_b = Cpu8085(mem)
        load_program(cpu_b, txt)
        cpu_b.run(sym["START"])

        cpu_l = Cpu8085(lex_mem)
        load_program(cpu_l, txt)
        cpu_l.run(lex_sym["START"])

        cnt_b = cpu_b.mem[sym["TOK_CNT"]]
        cnt_l = cpu_l.mem[lex_sym["TOK_CNT"]]
        assert cnt_b == cnt_l, f"{label}: TOK_CNT {cnt_b} != {cnt_l}"
        bytes_b = bytes(cpu_b.mem[0x2800 : 0x2800 + 2 * (cnt_b + 1)])
        bytes_l = bytes(cpu_l.mem[0x2800 : 0x2800 + 2 * (cnt_l + 1)])
        assert bytes_b == bytes_l, f"{label}: 2800H token stream diverged from Lexer/lexer.asm!"
    print("[PASS] T8_lexer_byte_compat     Phase-A [2800H] token streams match Lexer/lexer.asm 100% on sample1/2/3")

    # T9a: Syntax error - literal on LHS / decl
    exec_case("T9a_syntax_int_num", "int a = 5;\nint 5;\n", 0, 0, {}, expect_err_kind=1, expect_err_line=2)
    # T9b: Syntax error - missing semicolon
    exec_case("T9b_syntax_no_semi", "int a = 5\nint b = 2;\n", 0, 0, {}, expect_err_kind=1, expect_err_line=2)
    # T9c: Syntax error - out-of-grammar parentheses
    exec_case("T9c_syntax_parens", "int a = (1 + 2);\n", 0, 0, {}, expect_err_kind=1, expect_err_line=1)

    # T10: Semantic error - undeclared variable
    exec_case("T10a_undef_stmt", "int a = 1;\nx = a + 2;\n", 0, 0, {}, expect_err_kind=2, expect_err_line=2)
    exec_case("T10b_undef_expr", "int a = b + 1;\n", 0, 0, {}, expect_err_kind=2, expect_err_line=1)

    # T11: Semantic error - duplicate declaration
    exec_case("T11_redecl_var", "int a = 1;\nint b = 2;\nint a = 3;\n", 0, 0, {}, expect_err_kind=3, expect_err_line=3)

    # T12: Runtime error - divide by zero guarded cleanly without infinite loop
    cpu_d0, _ = exec_case(
        "T12_runtime_div_zero",
        "int a = 10;\nint b = 0;\nint c = a / b;\n",
        1, 2,
        {"a": 10, "b": 0, "c": 0},
        ["[DIV/0]", "a = 10 (0AH)", "b = 0 (00H)", "c = 0 (00H)"],
    )
    assert cpu_d0.mem[sym["RUNTIME_ERR"]] == 1

    print("[ALL PASS] 16 verification checks passed across assembler, lexer compat, codegen, runtime, and error paths.")

    if export_dir is not None:
        # Run fresh sample1 to collect exact telemetry for report
        cpu = Cpu8085(mem)
        steps = cpu.run(sym["START"])
        code_len = read_u16(cpu.mem, sym["CODE_LEN"])
        disasm = disassemble_8085(cpu.mem, 0x3A00, code_len)
        toks = read_tokens(cpu, sym)
        syms = read_symbols(cpu, sym)
        out_txt = read_cstr(cpu.mem, 0x7000)
        telemetry = {
            "compiler_bytes": comp_bytes,
            "compiler_start": f"{comp_start:04X}H",
            "compiler_end": f"{comp_end - 1:04X}H",
            "source_bytes": len(src_addrs),
            "sample1_steps": steps,
            "standalone_steps": standalone_steps,
            "tok_cnt": cpu.mem[sym["TOK_CNT"]],
            "stmt_cnt": cpu.mem[sym["STMT_CNT"]],
            "node_cnt": cpu.mem[sym["NODE_CNT"]],
            "max_depth": cpu.mem[sym["MAX_DEPTH"]],
            "sym_cnt": cpu.mem[sym["SYM_CNT"]],
            "code_entry": f"{read_u16(cpu.mem, sym['CODE_ENTRY']):04X}H",
            "rt_mul_addr": f"{read_u16(cpu.mem, sym['RT_MUL_ADDR']):04X}H",
            "rt_div_addr": f"{read_u16(cpu.mem, sym['RT_DIV_ADDR']):04X}H",
            "code_len": code_len,
            "out_len": read_u16(cpu.mem, sym["OUT_LEN"]),
            "tokens": [{"idx": i, "type": f"{t:02X}H", "val": f"{v:02X}H", "line": ln, "name": n} for i, (t, v, ln, n) in enumerate(toks)],
            "symbols": syms,
            "disassembly": disasm,
            "output_text": out_txt,
        }
        export_dir.mkdir(parents=True, exist_ok=True)
        (export_dir / "telemetry.json").write_text(json.dumps(telemetry, indent=2) + "\n")

        tex_lines = [
            f"\\newcommand{{\\CompBytes}}{{{comp_bytes}}}",
            f"\\newcommand{{\\CompStart}}{{{comp_start:04X}H}}",
            f"\\newcommand{{\\CompEnd}}{{{comp_end - 1:04X}H}}",
            f"\\newcommand{{\\SrcBytes}}{{{len(src_addrs)}}}",
            f"\\newcommand{{\\SampleSteps}}{{{steps}}}",
            f"\\newcommand{{\\StandaloneSteps}}{{{standalone_steps}}}",
            f"\\newcommand{{\\TokCnt}}{{{cpu.mem[sym['TOK_CNT']]}}}",
            f"\\newcommand{{\\StmtCnt}}{{{cpu.mem[sym['STMT_CNT']]}}}",
            f"\\newcommand{{\\NodeCnt}}{{{cpu.mem[sym['NODE_CNT']]}}}",
            f"\\newcommand{{\\MaxDepth}}{{{cpu.mem[sym['MAX_DEPTH']]}}}",
            f"\\newcommand{{\\SymCnt}}{{{cpu.mem[sym['SYM_CNT']]}}}",
            f"\\newcommand{{\\CodeLen}}{{{code_len}}}",
            f"\\newcommand{{\\UserCodeLen}}{{{code_len - 48}}}",
            f"\\newcommand{{\\OutLen}}{{{read_u16(cpu.mem, sym['OUT_LEN'])}}}",
        ]
        (export_dir / "report").mkdir(parents=True, exist_ok=True)
        (export_dir / "report" / "generated_values.tex").write_text("\n".join(tex_lines) + "\n")
        print(f"[EXPORT] Wrote telemetry.json and report/generated_values.tex to {export_dir}")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    export = base if "--export" in sys.argv else None
    run_suite(base / "bootstrap_compiler.asm", base.parent / "Lexer" / "lexer.asm", export)
