import os
import tempfile
import unittest

from migen import *
from migen.fhdl import verilog
from migen.fhdl.structure import _Fragment
from migen.fhdl.tools import list_signals, lower_basics
from migen.genlib.cdc import MultiReg
from migen.test.support import SimCase


class ZeroWidthCase(SimCase, unittest.TestCase):
    class TestBench(Module):
        def __init__(self):
            self.z = Signal(0)
            self.x = Signal(4)
            self.flag = Signal()
            self.o_cat = Signal(8)
            self.o_mul = Signal(5)
            self.o_add = Signal(5)
            self.o_neg = Signal((2, True))
            self.o_eq = Signal()
            self.o_mux = Signal(4)
            self.o_if = Signal(2)
            self.o_case = Signal(2)
            self.o_inv = Signal(4)
            self.r = Signal(0)
            self.comb += [
                self.o_cat.eq(Cat(self.x, self.z, ~self.z, self.x[2:2], Cat(), Replicate(self.x, 0), self.flag)),
                self.o_mul.eq(Cat(self.z * self.x, self.flag)),
                self.o_add.eq(self.x + self.z),
                self.o_neg.eq(-self.z),
                self.o_eq.eq(self.z == 0),
                self.o_mux.eq(Mux(self.z, 5, self.x)),
                If(self.z, self.o_if.eq(1)).Else(self.o_if.eq(2)),
                Case(self.z, {0: self.o_case.eq(3), "default": self.o_case.eq(1)}),
                self.o_inv.eq(~self.z),
                self.z.eq(self.x),
            ]
            self.sync += self.r.eq(self.x)

    def test_shapes(self):
        self.assertEqual(len(Signal(0)), 0)
        self.assertEqual(len(Signal(max=1)), 0)
        self.assertEqual(len(Signal(min=3, max=4)), 2)
        self.assertEqual(len(C(0, 0)), 0)
        self.assertEqual(len(self.tb.x[2:2]), 0)
        self.assertEqual(len(Replicate(self.tb.x, 0)), 0)
        self.assertEqual(len(Cat()), 0)
        self.assertEqual(len(Cat(self.tb.z * self.tb.x, self.tb.flag)), 5)
        for v in (Signal((0, True)), C(0, (0, True)), C(-1, 0)):
            self.assertEqual((len(v), v.signed), (0, False))
        self.assertEqual(C(1, 0).value, 0)
        self.assertEqual(Signal(0, reset=1).reset.value, 0)

    def test_sim(self):
        def gen():
            for x in range(16):
                for flag in range(2):
                    yield self.tb.x.eq(x)
                    yield self.tb.flag.eq(flag)
                    yield
                    self.assertEqual((yield self.tb.o_cat), x | flag << 4)
                    self.assertEqual((yield self.tb.o_mul), flag << 4)
                    self.assertEqual((yield self.tb.o_add), x)
                    self.assertEqual((yield self.tb.o_neg), 0)
                    self.assertEqual((yield self.tb.o_eq), 1)
                    self.assertEqual((yield self.tb.o_mux), x)
                    self.assertEqual((yield self.tb.o_if), 2)
                    self.assertEqual((yield self.tb.o_case), 3)
                    self.assertEqual((yield self.tb.o_inv), 0)
                    self.assertEqual((yield self.tb.z), 0)
                    self.assertEqual((yield self.tb.r), 0)
        self.run_with(gen())

    def test_target_reads(self):
        a, b, v, z = Signal(4), Signal(4), Signal(4), Signal(0)
        f = lower_basics(_Fragment([Array([a, b])[z].eq(v)]))
        self.assertEqual({s for s in list_signals(f) if not len(s)}, set())

    def test_verilog(self):
        tb = self.tb
        ios = {tb.x, tb.z, tb.flag, tb.o_cat, tb.o_mul, tb.o_neg, tb.o_mux}
        src = verilog.convert(tb, ios).main_source
        self.assertNotIn("[-1:0]", src)
        self.assertNotIn(" z", src)
        self.assertIn("assign o_cat = {flag, x};", src)
        self.assertIn("assign o_mul = {flag, (1'd0 * x)};", src)
        self.assertIn("assign o_mux = (1'd0 ? 3'd5 : x);", src)
        self.assertIn("case (1'd0)", src)


class LoweringCase(unittest.TestCase):
    def test_zero_shifted(self):
        m = Module()
        z, shift, y = Signal(0), Signal(32), Signal(8)
        m.comb += y.eq(z << shift)
        src = verilog.convert(m, {z, shift, y}).main_source
        self.assertNotIn("4294967", src)

    def test_empty_slice_target(self):
        m = Module()
        bus = Signal(8, reset=0x7b, name_override="bus")
        out = Signal(8, name_override="out")
        m.sync += bus[4:4].eq(1)
        m.comb += out.eq(bus)
        src = verilog.convert(m, {bus, out}).main_source
        self.assertIn("input [7:0] bus", src)
        self.assertNotIn("bus <=", src)

        m = Module()
        m.comb += bus[4:4].eq(1), out.eq(bus)
        def gen():
            yield bus.eq(0x25)
            yield
            self.assertEqual((yield out), 0x25)
        run_simulation(m, gen())

    def test_reset_less_partner(self):
        m = Module()
        m.clock_domains.cd_sys = ClockDomain(reset_less=True)
        z, o = Signal(0), Signal(2)
        m.sync += o.eq(z | ResetSignal("sys", allow_reset_less=True))
        verilog.convert(m, {o})

    def test_special_refused(self):
        for make in (lambda z: Instance("leaf", o_q=Cat()),
                     lambda z: TSTriple(0).get_tristate(z),
                     lambda z: TSTriple(1).get_tristate(Cat(z, Signal())),
                     lambda z: TSTriple(1).get_tristate(Cat(Signal(), Signal(4)[2:2])),
                     lambda z: Instance("leaf", o_q=z)):
            m = Module()
            z = Signal(0)
            m.specials += make(z)
            with self.assertRaises(ValueError):
                verilog.convert(m, {z})

    def test_wide_shift(self):
        m = Module()
        x, n, o = Signal(8), Signal(64), Signal(8)
        m.comb += o.eq(x << n)
        verilog.convert(m, {x, n, o})

    def test_zero_width_operands(self):
        m = Module()
        z, x, off = Signal(0), Signal(4, name_override="x"), Signal()
        o = [Signal(7, name_override="o0"), Signal(6, name_override="o1"), Signal(4, name_override="o2")]
        m.comb += [
            o[0].eq(Cat(Replicate(z, 3), x)),
            o[1].eq(Cat(z.part(off, 2), x)),
            o[2].eq(Replicate(z, 3) | x),
        ]
        src = verilog.convert(m, {z, x, off} | set(o)).main_source
        self.assertIn("assign o0 = {x};", src)
        self.assertIn("assign o1 = {x, 2'd0};", src)
        self.assertIn("assign o2 = (1'd0 | x);", src)

    def test_vcd(self):
        m = Module()
        z, x = Signal(0, name_override="zz"), Signal(name_override="xx")
        m.sync += x.eq(~x), z.eq(x)
        def gen():
            yield
            yield
        with tempfile.TemporaryDirectory() as d:
            run_simulation(m, gen(), vcd_name=os.path.join(d, "t.vcd"))
            with open(os.path.join(d, "t.vcd")) as f:
                vcd = f.read()
        self.assertIn(" xx ", vcd)
        self.assertNotIn(" zz ", vcd)

    def test_invert_wide_shift(self):
        m = Module()
        x, n, y = Signal(8), Signal(64), Signal(8)
        m.comb += y.eq(~(x << n))
        values = []
        def gen():
            yield
            values.append((yield y))
        run_simulation(m, gen())
        self.assertEqual(values, [255])

    def test_dropped_reads(self):
        m = Module()
        a, b, k, x, o = Signal(4), Signal(4), Signal(), Signal(4), Signal(4)
        z, y = Signal(0), Signal(0)
        m.comb += o.eq(Cat(Replicate(Array([a, b])[k], 0), x.part(Array([a, b])[k], 0),
                           z.part(Array([a, b])[k], 0), z.part(Array([a, b])[k], 2),
                           Array([z, y])[k], (a + b)[2:2], x))
        self.assertNotIn("case (", verilog.convert(m, {a, b, k, x, o}).main_source)

    def test_part_target(self):
        m = Module()
        z, off, d = Signal(0), Signal(), Signal()
        m.comb += z.part(off, 1).eq(d)
        with self.assertRaises(ValueError):
            verilog.convert(m, {off, d})

    def test_lowered_special(self):
        m = Module()
        i, o = Signal(0), Signal(0)
        m.specials += MultiReg(i, o)
        verilog.convert(m, {i, o})

    def test_replicate_target(self):
        m = Module()
        x, o = Signal(4, reset=5), Signal(4)
        m.comb += Replicate(x, 0).eq(1), o.eq(x)
        def gen():
            yield x.eq(3)
            yield
            self.assertEqual((yield o), 3)
        run_simulation(m, gen())

    def test_signed_partner(self):
        m = Module()
        z, s, c, f = Signal(0), Signal((1, True)), Signal(), Signal()
        w = Signal((2, True))
        o = [Signal(2) for _ in range(6)]
        m.comb += [
            o[0].eq(Cat(z | s, f)),
            o[1].eq(Cat(Mux(c, z, s), f)),
            o[2].eq(Cat(-z, f)),
            o[3].eq(Cat(z * s, f)),
            o[4].eq(Cat(z | w[0:1], f)),
            o[5].eq(Cat(z | (s < w), f)),
        ]
        src = verilog.convert(m, {z, s, c, f, w} | set(o)).main_source
        self.assertNotIn("{1'd0, 1'd0}", src)

    def test_contexts(self):
        m = Module()
        sel, o, p, z = Signal(), Signal(), Signal(), Signal(0)
        m.comb += Case(sel, {C(0, 0): o.eq(1), "default": o.eq(0)})
        m.specials += Instance("source", p_VALUE=C(0, 0), o_out=p)
        z.name_override = "z"
        m.sync += Display("%d", z)
        src = verilog.convert(m, {sel, o, p, z}).main_source
        self.assertNotIn("0'd", src)
        self.assertNotIn(" z", src)
        self.assertIn('$display("%d", 1\'d0);', src)

    def test_refused(self):
        with self.assertRaises(IndexError):
            Signal(0)[-1]
        with self.assertRaises(ValueError):
            Memory(0, 4)


class DepthOneMemoryCase(SimCase, unittest.TestCase):
    class TestBench(Module):
        def __init__(self):
            self.specials.mem = Memory(8, 1, init=[0x5a])
            self.port = self.mem.get_port(write_capable=True)
            self.specials += self.port

    def test_address(self):
        self.assertEqual(len(self.tb.port.adr), 0)
        p = self.tb.port
        src = verilog.convert(self.tb, {p.adr, p.dat_r, p.we, p.dat_w}).main_source
        self.assertIn("mem[1'd0] <= dat_w;", src)

    def test_sim(self):
        def gen():
            yield
            self.assertEqual((yield self.tb.port.dat_r), 0x5a)
            yield self.tb.port.dat_w.eq(0x33)
            yield self.tb.port.we.eq(1)
            yield
            yield self.tb.port.we.eq(0)
            yield
            yield
            self.assertEqual((yield self.tb.port.dat_r), 0x33)
        self.run_with(gen())
