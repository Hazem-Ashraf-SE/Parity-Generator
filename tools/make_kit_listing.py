#!/usr/bin/env python3
"""Turn the assembly file into hex machine code for an 8085 kit.

A kit has no assembler: you type the bytes in from the keypad, starting at the
start address. JMP/CALL contain absolute addresses, so the code must be
assembled for the address where you will enter it.

Usage:
    python tools/make_kit_listing.py [start_address_hex]   (default 8000)
Output: kit/parity_kit_listing_<start>H.txt
"""
import os
import re
import sys

REG = {"B": 0, "C": 1, "D": 2, "E": 3, "H": 4, "L": 5, "M": 6, "A": 7}
RP = {"B": 0x01, "D": 0x11, "H": 0x21, "SP": 0x31}
ONE = {"RRC": 0x0F, "RET": 0xC9, "HLT": 0x76}
IMM8 = {"ANI": 0xE6, "XRI": 0xEE, "CPI": 0xFE, "OUT": 0xD3}
ADDR16 = {"JMP": 0xC3, "JZ": 0xCA, "JNZ": 0xC2, "JC": 0xDA, "JNC": 0xD2,
          "CALL": 0xCD, "LDA": 0x3A, "STA": 0x32}
FIXED = {"INX H": 0x23, "INX D": 0x13, "DCX D": 0x1B, "DCX H": 0x2B,
         "STAX D": 0x12, "LDAX D": 0x1A, "PUSH D": 0xD5, "POP D": 0xD1,
         "XRA A": 0xAF}


def num(s):
    return int(s[:-1], 16) if s.endswith("H") else int(s)


def parse(path):
    prog, labels = [], {}
    for line in open(path, encoding="utf-8"):
        line = line.split(";")[0].strip()
        if not line:
            continue
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            labels[m.group(1).upper()] = len(prog)
            line = m.group(2).strip()
            if not line:
                continue
        p = line.replace(",", " ").split()
        prog.append((p[0].upper(), [x.upper() for x in p[1:]]))
    return prog, labels


def size(op, a):
    if " ".join([op] + a) in FIXED or op in ONE:
        return 1
    if op in IMM8 or op == "MVI":
        return 2
    if op in ADDR16 or op == "LXI":
        return 3
    if op in ("MOV", "INR", "DCR", "ORA", "CMP", "SUB"):
        return 1
    raise ValueError("unsupported: %s %s" % (op, a))


def encode(op, a, labels_addr):
    key = " ".join([op] + a)
    if key in FIXED: return [FIXED[key]]
    if op in ONE: return [ONE[op]]
    if op in IMM8: return [IMM8[op], num(a[0]) & 255]
    if op == "MVI": return [0x06 | REG[a[0]] << 3, num(a[1]) & 255]
    if op == "LXI":
        v = num(a[1]); return [RP[a[0]], v & 255, v >> 8]
    if op in ADDR16:
        v = labels_addr[a[0]] if a[0] in labels_addr else num(a[0])
        return [ADDR16[op], v & 255, v >> 8]
    if op == "MOV": return [0x40 | REG[a[0]] << 3 | REG[a[1]]]
    if op == "INR": return [0x04 | REG[a[0]] << 3]
    if op == "DCR": return [0x05 | REG[a[0]] << 3]
    if op == "ORA": return [0xB0 | REG[a[0]]]
    if op == "CMP": return [0xB8 | REG[a[0]]]
    if op == "SUB": return [0x90 | REG[a[0]]]
    raise ValueError(key)


def assemble(path, origin):
    prog, labels = parse(path)
    addr, addrs = origin, []
    for op, a in prog:
        addrs.append(addr)
        addr += size(op, a)
    labels_addr = {k: addrs[v] for k, v in labels.items()}
    out = []
    for (op, a), ad in zip(prog, addrs):
        out.append((ad, encode(op, a, labels_addr), op + " " + ", ".join(a)))
    return out, labels_addr


def main():
    origin = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x8000
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = os.path.join(root, "src", "parity_generator_checker.txt")
    rows, labels = assemble(src, origin)
    name = os.path.join(root, "kit", "parity_kit_listing_%04XH.txt" % origin)
    with open(name, "w", encoding="utf-8", newline="\n") as f:
        f.write("8085 kit listing - enter the bytes from address %04XH, then run from %04XH\n" % (origin, origin))
        f.write("Address  Bytes       Instruction\n")
        for ad, bs, text in rows:
            f.write("%04XH    %-11s %s\n" % (ad, " ".join("%02X" % b for b in bs), text))
        f.write("\nSubroutine addresses: " + ", ".join(
            "%s=%04XH" % (k, v) for k, v in sorted(labels.items(), key=lambda x: x[1])) + "\n")
        last = rows[-1][0] + len(rows[-1][1]) - 1
        f.write("Code occupies %04XH-%04XH (%d bytes). Data uses 8200H-8217H.\n" % (origin, last, last - origin + 1))
    print("written", name)


if __name__ == "__main__":
    main()
