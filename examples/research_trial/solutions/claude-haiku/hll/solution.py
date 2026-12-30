"""HyperLogLog cardinality counter (Flajolet, Fusy, Gandouet, Meunier 2007), stdlib only.

- m = 2048 registers (11 index bits); standard error about 1.04 / sqrt(m) = 2.3 %.
- Hash: 64-bit BLAKE2b digest of the UTF-8 text.
- Each register holds the largest "rank" (position of the first 1-bit) seen. Ranks are
  capped at 31 so each fits in 5 bits.
- Small counts use linear counting (m * ln(m / zeros)) while many registers are zero.
- Stored state is packed to 5 bits per register, i.e. 1280 bytes; pickling the counter
  gives roughly 1.3 kB.
"""
import hashlib
import math

_P = 11                      # index bits
_M = 1 << _P                 # 2048 registers
_W_BITS = 64 - _P            # 53 bits left for the rank
_CAP = 31                    # 5-bit register values
_ALPHA = 0.7213 / (1.0 + 1.079 / _M)


class Counter:
    __slots__ = ("_reg",)

    def __init__(self):
        self._reg = bytearray(_M)

    def add(self, text):
        data = str(text).encode("utf-8")
        h = int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), "big")
        idx = h >> _W_BITS
        w = h & ((1 << _W_BITS) - 1)
        rank = _W_BITS - w.bit_length() + 1
        if rank > _CAP:
            rank = _CAP
        if rank > self._reg[idx]:
            self._reg[idx] = rank

    def count(self):
        reg = self._reg
        zeros = reg.count(0)
        if zeros:
            linear = _M * math.log(_M / zeros)
            if linear <= 2.5 * _M:
                return int(round(linear))
        total = 0.0
        for r in reg:
            total += 2.0 ** (-r)
        est = _ALPHA * _M * _M / total
        return int(round(est))

    # Pack 5 bits per register so the pickled state is small.
    def __getstate__(self):
        acc = 0
        for r in self._reg:
            acc = (acc << 5) | r
        return acc.to_bytes(_M * 5 // 8, "big")

    def __setstate__(self, state):
        acc = int.from_bytes(state, "big")
        reg = bytearray(_M)
        for i in range(_M - 1, -1, -1):
            reg[i] = acc & 31
            acc >>= 5
        self._reg = reg
