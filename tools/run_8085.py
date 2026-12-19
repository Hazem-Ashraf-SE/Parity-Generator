#!/usr/bin/env python3
"""Minimal 8085 assembler + simulator (pure Python 3, no dependencies).

Runs the same .txt assembly file that is used in GNU 8085 Simulator, on
Linux, Windows and macOS. It supports only the instructions this project uses.

Usage:
    python tools/run_8085.py src/parity_project.txt
"""
import re
import sys

PAIRS = {"B": "C", "D": "E", "H": "L"}


class CPU:
    def __init__(self, source):
        self.prog, self.labels = [], {}
        self._assemble(source)
        self.mem = bytearray(65536)
        self.r = dict.fromkeys("ABCDEHL", 0)
        self.z = self.c = 0
        self.sp = 0xFFFF
        self.pc = 0
        self.leds = []      # every value sent with OUT
        self.steps = 0

    # ---------- assembler ----------
    def _assemble(self, source):
        for line in source.splitlines():
            line = line.split(";")[0].strip()
            if not line:
                continue
            m = re.match(r"^(\w+):\s*(.*)$", line)
            if m:
                self.labels[m.group(1).upper()] = len(self.prog)
                line = m.group(2).strip()
                if not line:
                    continue
            parts = line.replace(",", " ").split()
            self.prog.append((parts[0].upper(), [p.upper() for p in parts[1:]]))

    @staticmethod
    def _num(s):
        return int(s[:-1], 16) if s.endswith("H") else int(s)

    # ---------- helpers ----------
    def rp(self, hi):
        return (self.r[hi] << 8) | self.r[PAIRS[hi]]

    def set_rp(self, hi, v):
        self.r[hi] = (v >> 8) & 255
        self.r[PAIRS[hi]] = v & 255

    def get(self, o):
        return self.mem[self.rp("H")] if o == "M" else self.r[o]

    def put(self, o, v):
        if o == "M":
            self.mem[self.rp("H")] = v & 255
        else:
            self.r[o] = v & 255

    def push(self, hi, lo):
        self.sp = (self.sp - 1) & 0xFFFF
        self.mem[self.sp] = hi
        self.sp = (self.sp - 1) & 0xFFFF
        self.mem[self.sp] = lo

    def pop(self):
        lo = self.mem[self.sp]
        self.sp = (self.sp + 1) & 0xFFFF
        hi = self.mem[self.sp]
        self.sp = (self.sp + 1) & 0xFFFF
        return hi, lo

    def _zf(self, v):
        self.z = int((v & 255) == 0)

    # ---------- execution ----------
    def run(self, start=0, max_steps=5_000_000):
        """Run from instruction index `start` until HLT."""
        self.pc = start
        while self.step(max_steps):
            pass

    def call(self, label, **regs):
        """Call one subroutine (like CALL label) and return when it RETs."""
        for k, v in regs.items():
            self.r[k] = v
        self.push(0xFF, 0xFF)            # sentinel return address
        self.pc = self.labels[label.upper()]
        while self.pc != -1:
            self.step(5_000_000)

    def step(self, max_steps):
        self.steps += 1
        if self.steps > max_steps:
            raise RuntimeError("program does not stop (too many steps)")
        op, a = self.prog[self.pc]
        self.pc += 1
        n = self._num
        if op == "JMP":
            self.pc = self.labels[a[0]]
        elif op == "JZ":
            if self.z: self.pc = self.labels[a[0]]
        elif op == "JNZ":
            if not self.z: self.pc = self.labels[a[0]]
        elif op == "JC":
            if self.c: self.pc = self.labels[a[0]]
        elif op == "JNC":
            if not self.c: self.pc = self.labels[a[0]]
        elif op == "CALL":
            self.push(self.pc >> 8, self.pc & 255)   # return address (instruction index)
            self.pc = self.labels[a[0]]
        elif op == "RET":
            hi, lo = self.pop()
            self.pc = (hi << 8) | lo
            if self.pc == 0xFFFF:                    # returned to call() sentinel
                self.pc = -1
        elif op == "HLT":
            return False
        elif op == "LXI":
            v = n(a[1])
            if a[0] == "SP": self.sp = v
            else: self.set_rp(a[0], v)
        elif op == "MVI": self.put(a[0], n(a[1]))
        elif op == "MOV": self.put(a[0], self.get(a[1]))
        elif op == "INX": self.set_rp(a[0], self.rp(a[0]) + 1)
        elif op == "DCX": self.set_rp(a[0], self.rp(a[0]) - 1)
        elif op == "INR": self.put(a[0], self.get(a[0]) + 1); self._zf(self.get(a[0]))
        elif op == "DCR": self.put(a[0], self.get(a[0]) - 1); self._zf(self.get(a[0]))
        elif op == "RRC":
            c = self.r["A"] & 1
            self.r["A"] = (self.r["A"] >> 1) | (c << 7)
            self.c = c
        elif op == "ANI": self.r["A"] &= n(a[0]); self._zf(self.r["A"]); self.c = 0
        elif op == "XRI": self.r["A"] ^= n(a[0]); self._zf(self.r["A"]); self.c = 0
        elif op == "XRA": self.r["A"] ^= self.get(a[0]); self._zf(self.r["A"]); self.c = 0
        elif op == "ORA": self.r["A"] |= self.get(a[0]); self._zf(self.r["A"]); self.c = 0
        elif op == "CPI":
            v = self.r["A"] - n(a[0]); self.c = int(v < 0); self._zf(v)
        elif op == "CMP":
            v = self.r["A"] - self.get(a[0]); self.c = int(v < 0); self._zf(v)
        elif op == "SUB":
            v = self.r["A"] - self.get(a[0]); self.c = int(v < 0)
            self.r["A"] = v & 255; self._zf(v)
        elif op == "STAX": self.mem[self.rp(a[0])] = self.r["A"]
        elif op == "LDAX": self.r["A"] = self.mem[self.rp(a[0])]
        elif op == "LDA": self.r["A"] = self.mem[n(a[0])]
        elif op == "STA": self.mem[n(a[0])] = self.r["A"]
        elif op == "OUT": self.leds.append(self.r["A"])
        elif op == "PUSH": self.push(self.r[a[0]], self.r[PAIRS[a[0]]])
        elif op == "POP":
            hi, lo = self.pop(); self.r[a[0]] = hi; self.r[PAIRS[a[0]]] = lo
        else:
            raise NotImplementedError("instruction not supported by the simulator: " + op)
        return True


def hexdump(mem, start, n):
    return " ".join("%02X" % b for b in mem[start:start + n])


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 1
    with open(argv[1], encoding="utf-8") as f:
        cpu = CPU(f.read())
    cpu.run()
    print("Data   8200H-8207H :", hexdump(cpu.mem, 0x8200, 8))
    print("Parity 8210H-8217H :", hexdump(cpu.mem, 0x8210, 8))
    print("LED port (OUT 01H) :", " ".join("%02X" % v for v in cpu.leds))
    print("Instructions executed:", cpu.steps)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
