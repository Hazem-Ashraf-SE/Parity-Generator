"""Tests for the 8085 parity project. Run:  python -m unittest discover -s tests -v"""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from run_8085 import CPU  # noqa: E402

SRC = os.path.join(ROOT, "src", "parity_generator_checker.txt")


def new_cpu():
    with open(SRC, encoding="utf-8") as f:
        cpu = CPU(f.read())
    cpu.sp = 0x82FF
    return cpu


def load_frame(cpu, frame):
    cpu.mem[0x8200:0x8208] = bytes(frame)


class ParityProject(unittest.TestCase):
    def test_demo_program(self):
        cpu = new_cpu()
        cpu.run()
        self.assertEqual(list(cpu.mem[0x8210:0x8218]), [0, 1, 0, 0, 1, 0, 1, 0])
        # OK pattern, 5 flashes, then faulty byte number 3
        self.assertEqual(cpu.leds, [0x80] + [0xFF, 0x00] * 5 + [0x03])

    def test_project_examples(self):
        cpu = new_cpu()
        cpu.call("PARITY", A=0x5A)
        self.assertEqual(cpu.r["A"], 0x00)                                # four 1s
        cpu.call("PARITY", A=0x07)
        self.assertEqual(cpu.r["A"], 0x01)                                # three 1s

    def test_parity_all_256_values(self):
        cpu = new_cpu()
        for value in range(256):
            cpu.call("PARITY", A=value)
            self.assertEqual(cpu.r["A"], bin(value).count("1") % 2, hex(value))

    def test_generator_random_frames(self):
        rnd = random.Random(1)
        for _ in range(50):
            cpu = new_cpu()
            frame = [rnd.randrange(256) for _ in range(8)]
            load_frame(cpu, frame)
            cpu.call("GEN")
            expected = [bin(b).count("1") % 2 for b in frame]
            self.assertEqual(list(cpu.mem[0x8210:0x8218]), expected)

    def test_checker_accepts_good_frame(self):
        cpu = new_cpu()
        load_frame(cpu, [0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0])
        cpu.call("GEN")
        cpu.call("CHECK")
        self.assertEqual(cpu.r["A"], 0)

    def test_every_single_bit_error_is_found(self):
        for byte_no in range(8):
            for bit in range(8):
                cpu = new_cpu()
                load_frame(cpu, [0x5A, 0x07, 0x00, 0xFF, 0x7F, 0x3C, 0x01, 0xA5])
                cpu.call("GEN")
                cpu.mem[0x8200 + byte_no] ^= 1 << bit
                cpu.call("CHECK")
                self.assertEqual(cpu.r["A"], byte_no + 1, (byte_no, bit))

    def test_two_bit_error_is_not_found(self):
        """Limitation of parity: two flipped bits in one byte go unnoticed."""
        cpu = new_cpu()
        load_frame(cpu, [0x5A, 0x07, 0x00, 0xFF, 0x7F, 0x3C, 0x01, 0xA5])
        cpu.call("GEN")
        cpu.mem[0x8203] ^= 0b00000011
        cpu.call("CHECK")
        self.assertEqual(cpu.r["A"], 0)


if __name__ == "__main__":
    unittest.main()
