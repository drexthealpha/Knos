"""Jump consistent hash (Lamping and Veach, 2014, https://arxiv.org/abs/1406.2294)."""

_MASK = (1 << 64) - 1


def bucket(key, n):
    """Return the bucket, 0 to n - 1, of the 64-bit whole number `key`.

    Going from n to n + 1 buckets moves 1 key in n + 1, always to the new bucket.
    A negative key is read as its unsigned 64-bit equivalent.
    """
    if n < 1:
        raise ValueError("n must be at least 1")
    key &= _MASK
    b, j = -1, 0
    while j < n:
        b = j
        key = (key * 2862933555777941757 + 1) & _MASK
        j = int((b + 1) * ((1 << 31) / ((key >> 33) + 1)))
    return b
