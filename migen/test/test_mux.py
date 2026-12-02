import unittest

from migen import *


def evaluate(m, selects):
    values = []
    def gen():
        for select in selects:
            values.append((yield Mux(select, 1, 2)))
    run_simulation(m, gen())
    return values


class MuxCase(unittest.TestCase):
    def test_select_on_its_width(self):
        m = Module()
        m.specials.mem = Memory(3, 1, init=[7])
        self.assertEqual(evaluate(m, [~C(0, 1), ~C(1, 1), ~m.mem[0]]), [1, 2, 2])

    def test_wide_positive_select(self):
        self.assertEqual(evaluate(Module(), [C(2) << Signal(64)]), [1])
