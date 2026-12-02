import unittest

from migen import *
from migen.fhdl import verilog


class NamespaceCase(unittest.TestCase):
    def test_unique(self):
        m = Module()
        a = Signal(4, name_override="a")
        b = Signal(4, name_override="a")
        c = Signal(4, name_override="a_1")
        o = Signal(6)
        m.comb += o.eq(a + b + c)
        src = verilog.convert(m, {a, b, c, o}).main_source
        for n in ("a", "a_1", "a_2"):
            self.assertEqual(src.count("input [3:0] " + n + ",\n"), 1)
        self.assertIn("assign o = ((a + a_2) + a_1);", src)

    def test_keyword_suffix(self):
        m = Module()
        a = Signal(name_override="logic")
        b = Signal(name_override="logic_1")
        o = Signal(2)
        m.comb += o.eq(Cat(a, b))
        src = verilog.convert(m, {a, b, o}).main_source
        self.assertIn("assign o = {logic_1, logic_2};", src)
