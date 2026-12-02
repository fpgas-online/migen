import unittest

from migen import *
from migen.fhdl import verilog


def _convert(m, ios):
    return verilog.convert(m, ios).main_source


class AttributeCase(unittest.TestCase):
    def test_values(self):
        m = Module()
        s = Signal(attr={("a", "x\"y\\z"), ("b", True), ("c", 3), "keep"})
        o = Signal()
        m.comb += o.eq(s)
        self.assertIn("(* keep = \"true\", a = \"x\\\"y\\\\z\", b = 1, c = 3 *)", _convert(m, {o}))

    def test_newline(self):
        m = Module()
        s = Signal(attr={("note", "a\nb")})
        o = Signal()
        m.comb += o.eq(s)
        self.assertIn("(* note = \"a\\nb\" *)", _convert(m, {o}))

    def test_carriage_return(self):
        m = Module()
        s = Signal(attr={("note", "a\r\nb")})
        o = Signal()
        m.comb += o.eq(s)
        self.assertIn("(* note = \"a\\015\\nb\" *)", _convert(m, {o}))
