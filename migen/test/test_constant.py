import unittest

from migen import *
from migen.fhdl import verilog
from migen.test.support import SimCase


class ConstantCase(SimCase, unittest.TestCase):
    class TestBench(Module):
        def __init__(self):
            self.sigs = [
                (Signal(3), Constant(0), 0),
                (Signal(3), Constant(5), 5),
                (Signal(3), Constant(1, 2), 1),
                (Signal(3), Constant(-1, 7), 7),
                (Signal(3), Constant(0b10101)[:3], 0b101),
                (Signal(3), Constant(0b10101)[1:4], 0b10),
                (Signal(4), Constant(0b1100)[::-1], 0b0011),
            ]
            self.comb += [a.eq(b) for a, b, c in self.sigs]

    def test_comparisons(self):
        def gen():
            for s, l, v in self.tb.sigs:
                s = yield s
                self.assertEqual(
                    s, int(v),
                    "got {}, want {} from literal {}".format(
                        s, v, l))
        self.run_with(gen())


class WrapCase(unittest.TestCase):
    def test_value(self):
        for value, bits_sign, wrapped in [(-1, (4, False), 15), (20, 4, 4),
                                          (20, (4, True), 4), (-20, (4, True), -4)]:
            self.assertEqual(Constant(value, bits_sign).value, wrapped)

    def test_reset(self):
        s = [Signal(4, reset=-1), Signal(4, reset=C(20)), Signal(4), Signal((4, True), reset=15)]
        s[2].reset = -1
        self.assertEqual([x.reset.value for x in s], [15, 4, 15, -1])

    def test_simulated(self):
        m = Module()
        m.r = Signal(4, reset=-1)
        m.specials.mem = Memory(8, 2, init=[-1, 0x1ff])
        values = []
        def gen():
            values.append((yield m.r))
            values.append((yield m.r == 15))
            values.append((yield m.mem[0]))
            values.append((yield m.mem[1]))
        run_simulation(m, gen())
        self.assertEqual(values, [15, 1, 255, 255])


class PrintCase(unittest.TestCase):
    def test_wrapped(self):
        m = Module()
        o = [Signal(4) for _ in range(5)]
        r = Signal(4, reset=-1)
        m.sync += [
            o[0].eq(Constant(-1, (4, False))),
            o[1].eq(Constant(20, 4)),
            o[2].eq(Constant(20, (4, True))),
            o[3].eq(Constant(-20, (4, True))),
            o[4].eq(r),
        ]
        src = verilog.convert(m, set(o)).main_source
        self.assertIn("<= 4'd15;", src)
        self.assertIn("<= 4'd4;", src)
        self.assertIn("<= 4'sd4;", src)
        self.assertIn("<= 4'sd12;", src)
        self.assertIn("r = 4'd15;", src)
        self.assertNotIn("d-", src)

    def test_wide(self):
        m = Module()
        o = Signal(4096)
        m.comb += o.eq(Constant(-1, (4096, False)))
        self.assertIn("4096'h" + "f"*1024 + ";", verilog.convert(m, {o}).main_source)

    def test_memory_rows(self):
        m = Module()
        m.specials.mem = Memory(8, 4, init=[-1, 0x1ff, 3])
        p = m.mem.get_port()
        m.specials += p
        r = verilog.convert(m, {p.adr, p.dat_r})
        self.assertEqual(r.data_files["mem.init"], "FF\nFF\n03\n")
