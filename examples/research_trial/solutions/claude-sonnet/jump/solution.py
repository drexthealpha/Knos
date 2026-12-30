"""Jump consistent hash (Lamping and Veach 2014, arXiv:1406.2294)."""

_MASK = (1 << 64) - 1


def bucket(key, n):
    """Bucket 0..n-1 for a 64-bit whole number; growing n moves keys only to the new bucket."""
    if n < 1:
        raise ValueError("n must be at least 1")
    key &= _MASK
    b, j = -1, 0
    while j < n:
        b = j
        key = (key * 2862933555777941757 + 1) & _MASK
        j = int((b + 1) * ((1 << 31) / ((key >> 33) + 1)))
    return b
