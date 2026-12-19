"""Checks the hex machine code for the kit by decoding it again (independent code path)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_kit_listing as k  # noqa: E402

SRC = os.path.join(ROOT, "src", "parity_generator_checker.txt")
NAMES = "BCDEHLMA"


def decode(mem, pc):
    """Return (text, length) of the instruction at pc, using the 8085 opcode map."""
    b = mem[pc]
    w16 = lambda: mem[pc + 1] | mem[pc + 2] << 8  # noqa: E731
    table = {0xC3: "JMP", 0xCA: "JZ", 0xC2: "JNZ", 0xDA: "JC", 0xD2: "JNC",
             0xCD: "CALL", 0x3A: "LDA", 0x32: "STA"}
    if b in table:
        return "%s %04X" % (table[b], w16()), 3
    fixed = {0x76: "HLT", 0xC9: "RET", 0x0F: "RRC", 0xAF: "XRA A", 0x23: "INX H",
             0x13: "INX D", 0x1B: "DCX D", 0x12: "STAX D", 0x1A: "LDAX D",
             0xD5: "PUSH D", 0xD1: "POP D"}
    if b in fixed:
        return fixed[b], 1
    imm = {0xE6: "ANI", 0xEE: "XRI", 0xFE: "CPI", 0xD3: "OUT"}
    if b in imm:
        return "%s %02X" % (imm[b], mem[pc + 1]), 2
    if b in (0x21, 0x11, 0x31):
        return "LXI %s %04X" % ({0x21: "H", 0x11: "D", 0x31: "SP"}[b], w16()), 3
    if b & 0xC7 == 0x06:
        return "MVI %s %02X" % (NAMES[b >> 3 & 7], mem[pc + 1]), 2
    if b & 0xC7 == 0x04:
        return "INR " + NAMES[b >> 3 & 7], 1
    if b & 0xC7 == 0x05:
        return "DCR " + NAMES[b >> 3 & 7], 1
    if b & 0xC0 == 0x40:
        return "MOV %s %s" % (NAMES[b >> 3 & 7], NAMES[b & 7]), 1
    if b & 0xF8 == 0xB0:
        return "ORA " + NAMES[b & 7], 1
    if b & 0xF8 == 0xB8:
        return "CMP " + NAMES[b & 7], 1
    if b & 0xF8 == 0x90:
        return "SUB " + NAMES[b & 7], 1
    raise ValueError("unknown opcode %02X at %04X" % (b, pc))


def norm(op, a, labels):
    """Source instruction in the same text form as decode(); labels become addresses."""
    wide = op in ("LXI", "LDA", "STA")
    ops = []
    for x in a:
        if x in labels:
            ops.append("%04X" % labels[x])
        elif x[0].isdigit() and x.endswith("H"):
            ops.append(("%04X" if wide else "%02X") % int(x[:-1], 16))
        else:
            ops.append(x)
    return (op + " " + " ".join(ops)).strip()


class KitListing(unittest.TestCase):
    def test_roundtrip_at_8000H_and_2000H(self):
        for origin in (0x8000, 0x2000):
            rows, labels = k.assemble(SRC, origin)
            mem = {}
            for ad, bs, _ in rows:
                for i, v in enumerate(bs):
                    mem[ad + i] = v
            prog, _ = k.parse(SRC)
            pc = origin
            for (op, a), (ad, bs, _) in zip(prog, rows):
                self.assertEqual(pc, ad)
                text, n = decode(mem, pc)
                self.assertEqual(text, norm(op, a, labels), "%04X" % pc)
                self.assertEqual(n, len(bs))
                pc += n

    def test_code_does_not_touch_data_area(self):
        rows, _ = k.assemble(SRC, 0x8000)
        last = rows[-1][0] + len(rows[-1][1]) - 1
        self.assertLess(last, 0x8200)


if __name__ == "__main__":
    unittest.main()
