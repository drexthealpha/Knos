"""Jump consistent hash (Lamping and Veach 2014), Python standard library only.

bucket(key, n) maps a 64-bit key to a bucket in [0, n-1]. It needs no table: a
64-bit linear congruential generator seeded by the key jumps between candidate
buckets, and each jump lands with probability chosen so that keys spread evenly.
Growing n by one moves only the keys that land in the new bucket.
"""

_MASK64 = (1 << 64) - 1
_LCG_MUL = 2862933555777941757


def bucket(key, n):
    n = int(n)
    if n < 1:
        raise ValueError("n must be at least 1")
    key = int(key) & _MASK64
    b, j = -1, 0
    while j < n:
        b = j
        key = (key * _LCG_MUL + 1) & _MASK64
        j = int((b + 1) * ((1 << 31) / ((key >> 33) + 1)))
    return b
