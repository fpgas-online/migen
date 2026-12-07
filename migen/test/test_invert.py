import unittest
import warnings

from migen import *


class InvertCase(unittest.TestCase):
    def test_comparison(self):
        a, b, o = Signal(2), Signal(2), Signal()
        m = Module()
        m.comb += o.eq(~(a == b))
        values = []
        def gen():
            for va, vb in ((1, 1), (1, 2)):
                yield a.eq(va)
                yield b.eq(vb)
                yield
                values.append((yield o))
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            run_simulation(m, gen())
        self.assertEqual(values, [0, 1])
