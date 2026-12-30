"""Approximate count of different visitors: HyperLogLog with 2048 five-bit registers.

Registers and hashing follow Flajolet, Fusy, Gandouet and Meunier (2007). The estimate uses
Ertl's improved formula (2017, https://arxiv.org/abs/1702.01284), because the 2007 formula is
biased between about 2.5 and 5 visitors per register; this one needs no switch between ranges.
"""

import hashlib
import math

P = 11                # 2**11 = 2048 registers, standard error about 2.3 %
M = 1 << P
BITS = 5              # bits per register
TOP = (1 << BITS) - 1  # largest register value; reached with probability 2**-30 per visitor
Q = TOP - 1           # hash bits used for the register value


class Counter:
    __slots__ = ("_packed",)

    def __init__(self):
        self._packed = bytearray(M * BITS // 8)  # 1280 bytes

    def add(self, text):
        """Note a visitor. Noting the same one again changes nothing."""
        data = text.encode("utf-8", "surrogatepass")
        h = int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), "big")
        index = h & (M - 1)
        rest = (h >> P) & ((1 << Q) - 1)
        rank = Q - rest.bit_length() + 1      # position of the first 1 bit, 1 .. TOP
        byte, shift = divmod(index * BITS, 8)
        pair = self._packed[byte:byte + 2]    # one byte only at the very end
        word = int.from_bytes(pair, "little")
        if rank > (word >> shift) & TOP:
            word = word & ~(TOP << shift) | rank << shift
            self._packed[byte:byte + 2] = word.to_bytes(len(pair), "little")

    def count(self):
        """About how many different visitors were noted (a whole number)."""
        histogram = [0] * (TOP + 1)
        for value in self._registers():
            histogram[value] += 1
        if histogram[0] == M:
            return 0
        z = M * _tau(1 - histogram[TOP] / M)
        for k in range(Q, 0, -1):
            z = 0.5 * (z + histogram[k])
        z += M * _sigma(histogram[0] / M)
        return round(M * M / (2 * math.log(2) * z))

    def _registers(self):
        for start in range(0, len(self._packed), BITS):     # 5 bytes hold 8 registers
            word = int.from_bytes(self._packed[start:start + BITS], "little")
            for _ in range(8):
                yield word & TOP
                word >>= BITS

    def __getstate__(self):
        return bytes(self._packed)

    def __setstate__(self, state):
        self._packed = bytearray(state)


def _sigma(x):
    """x + sum of x**(2**k) * 2**(k-1), for 0 <= x < 1."""
    y, z = 1.0, x
    while True:
        x *= x
        old = z
        z += x * y
        y += y
        if z == old:
            return z


def _tau(x):
    if x <= 0.0 or x >= 1.0:
        return 0.0
    y, z = 1.0, 1 - x
    while True:
        x = math.sqrt(x)
        old = z
        y *= 0.5
        z -= (1 - x) ** 2 * y
        if z == old:
            return z / 3
