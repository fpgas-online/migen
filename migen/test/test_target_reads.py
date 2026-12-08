import unittest

from migen import *
from migen.fhdl import verilog
from migen.fhdl.structure import _Fragment
from migen.fhdl.tools import list_targets, lower_basics, lower_complex_parts, lower_complex_slices


class ArrayKeyCase(unittest.TestCase):
    def check(self, make_key):
        m = Module()
        k0, k1, s = Signal(name_override="k0"), Signal(name_override="k1"), Signal()
        a, b, v = Signal(4), Signal(4), Signal(4)
        m.comb += Array([a, b])[make_key(k0, k1, s)].eq(v)
        src = verilog.convert(m, {k0, k1, s, a, b, v}).main_source
        for k in "k0", "k1":
            self.assertIn("input " + k, src)
            self.assertNotIn(k + " <=", src)

    def test_array(self):
        self.check(lambda k0, k1, s: Array([k0, k1])[s])

    def test_slice(self):
        self.check(lambda k0, k1, s: (k0 + k1)[0])


class PartOffsetCase(unittest.TestCase):
    def test_offset(self):
        k0, k1, s, x, v = Signal(), Signal(), Signal(), Signal(8), Signal(2)
        for offset in (Array([k0, k1])[s], (k0 + k1)[0:2]):
            for lower in (lambda f: lower_basics(lower_complex_slices(f)), lower_complex_parts):
                f = lower(_Fragment([x.part(offset, 2).eq(v)]))
                self.assertEqual(list_targets(f) & {k0, k1}, set())
