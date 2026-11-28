import gc
import unittest
import weakref

from migen import *


class _Traced(Module):
    def __init__(self):
        self.a = Signal()
        self.b = Signal()

    def late(self):
        self.c = Signal()
        return self.c


class _Slotted:
    __slots__ = ("a", "b")

    def __init__(self):
        self.a = Signal()
        self.b = Signal()


def _index(signal):
    return signal.backtrace[-2]


class TracerCase(unittest.TestCase):
    def test_not_kept_alive(self):
        ref = weakref.ref(_Traced())
        gc.collect()
        self.assertIsNone(ref())

    def test_indices(self):
        x, y = _Traced(), _Traced()
        self.assertEqual(_index(x.a), _index(x.b))
        self.assertEqual(_index(x.a)[0], "traced")
        self.assertEqual(_index(y.a)[1], _index(x.a)[1] + 1)

    def test_index_kept_while_others_collected(self):
        x = _Traced()
        for _ in range(100):
            _Traced()
        gc.collect()
        self.assertEqual(_index(x.late()), _index(x.a))

    def test_indices_not_reused(self):
        indices = [_index(_Traced().a)[1] for _ in range(100)]
        self.assertEqual(indices, list(range(indices[0], indices[0] + 100)))

    def test_not_weakly_referenceable(self):
        x = _Slotted()
        self.assertEqual(_index(x.a), _index(x.b))
        indices = [_index(_Slotted().a)[1] for _ in range(100)]
        self.assertEqual(indices, list(range(indices[0], indices[0] + 100)))
