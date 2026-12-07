import unittest

from migen import *


def _same_slices(a, b):
    return a.value is b.value and a.start == b.start and a.stop == b.stop


class SignalSizeCase(unittest.TestCase):
    def setUp(self):
        self.i = C(0xaa)
        self.j = C(-127)
        self.s = Signal((13, True))

    def test_len(self):
        self.assertEqual(len(self.s), 13)
        self.assertEqual(len(self.i), 8)
        self.assertEqual(len(self.j), 8)

    def test_index_out_of_range(self):
        self.assertTrue(_same_slices(self.s[-13], self.s[0]))
        for key in (13, -14):
            with self.assertRaises(IndexError):
                self.s[key]

    def test_reversed_slice(self):
        with self.assertRaises(IndexError):
            self.s[3:1]

    def test_memory_location(self):
        mem = Memory(13, 2)
        self.assertEqual(len(mem[0]), 13)
        self.assertEqual(len(Cat(mem[0], mem[1][:4])), 17)
