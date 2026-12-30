"""HyperLogLog (Flajolet et al. 2007) with 2048 registers of 5 bits (1280 bytes).

The estimate is Ertl's improved estimator (arXiv:1702.01284), which needs no
switch between formulas for small and large counts.
"""
import hashlib
import math

_P = 11
_M = 1 << _P
_MAX = 31  # largest value of a 5-bit register


def _sigma(x):
    if x == 1.0:
        return math.inf
    y, z = 1.0, x
    while True:
        x *= x
        old, z = z, z + x * y
        y += y
        if z == old:
            return z


def _tau(x):
    if x == 0.0 or x == 1.0:
        return 0.0
    y, z = 1.0, 1.0 - x
    while True:
        x = math.sqrt(x)
        old, y = z, y * 0.5
        z -= (1.0 - x) ** 2 * y
        if z == old:
            return z / 3.0


class Counter:
    def __init__(self):
        # one spare byte, so that every register can be read as two bytes
        self.bits = bytearray((_M * 5 + 7) // 8 + 1)

    def add(self, text):
        data = text.encode("utf-8", "surrogatepass")
        h = int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), "big")
        index = h >> (64 - _P)
        rest = h & ((1 << (64 - _P)) - 1)
        rank = min(64 - _P - rest.bit_length() + 1, _MAX)
        byte, shift = divmod(index * 5, 8)
        pair = self.bits[byte] | self.bits[byte + 1] << 8
        if rank > (pair >> shift) & 31:
            pair = pair & ~(31 << shift) | rank << shift
            self.bits[byte] = pair & 255
            self.bits[byte + 1] = pair >> 8

    def count(self):
        whole = int.from_bytes(self.bits, "little")
        c = [0] * (_MAX + 1)
        for i in range(_M):
            c[(whole >> (5 * i)) & 31] += 1
        z = _M * _tau(1.0 - c[_MAX] / _M)
        for k in range(_MAX - 1, 0, -1):
            z = 0.5 * (z + c[k])
        z += _M * _sigma(c[0] / _M)
        return round(_M * _M / (2.0 * math.log(2.0) * z))
