import unittest

from migen import *
from migen.fhdl import verilog
from migen.fhdl.specials import Tristate
from migen.fhdl.tools import list_targets
from migen.build.lattice.common import lattice_ice40_special_overrides


class SliceTargetCase(unittest.TestCase):
    def test_cat(self):
        a, b, x = Signal(2, name="a"), Signal(2, name="b"), Signal(2, name="x")
        m = Module()
        m.comb += Cat(a, b)[1:3].eq(x)
        self.assertIn("assign {b[0], a[1]} = x;", verilog.convert(m, {a, b, x}).main_source)

    def test_reversed(self):
        p, x, sel = Signal(4, name="p"), Signal(2, name="x"), Signal(name="sel")
        m = Module()
        m.sync += If(sel, p[::-1][0:2].eq(x)).Else(p[::-1][2:4].eq(x))
        src = verilog.convert(m, {p, x, sel}).main_source
        self.assertIn("{p[2], p[3]} <= x;", src)
        self.assertIn("{p[0], p[1]} <= x;", src)

    def test_slice(self):
        c, x = Signal(4, name="c"), Signal(2, name="x")
        m = Module()
        m.comb += c[1:4][1:3].eq(x)
        self.assertIn("assign c[3:2] = x;", verilog.convert(m, {c, x}).main_source)

    def test_targets(self):
        a, b, x = Signal(2), Signal(2), Signal(2)
        self.assertEqual(list_targets(Cat(a, b)[0:2].eq(x)), {a})
        self.assertEqual(list_targets(Cat(a, b)[1:3].eq(x)), {a, b})

    def test_simulated(self):
        m = Module()
        a, b, x = Signal(2), Signal(2), Signal(2)
        m.sync += b.eq(b + 1)
        m.comb += Cat(a, b)[0:2].eq(x)
        values = []
        def gen():
            for _ in range(3):
                yield
                values.append((yield b))
        run_simulation(m, gen())
        self.assertEqual(values, [1, 2, 3])

    def test_special_override(self):
        io, o, oe = Signal(2, name="io"), Signal(2, name="o"), Signal(name="oe")
        a, b = Signal(2, name="a"), Signal(2, name="b")
        m = Module()
        m.specials += Tristate(io, o, oe, Cat(a, b)[1:3])
        src = verilog.convert(m, {io, o, oe, a, b},
                              special_overrides=lattice_ice40_special_overrides).main_source
        self.assertIn(".D_IN_0({a[1]})", src)
        self.assertIn(".D_IN_0({b[0]})", src)
