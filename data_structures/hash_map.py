"""Hash map with separate chaining - fast lookup of songs / playlists / play counts.

Each bucket is a list of (key, value) pairs. When the load factor
(items / buckets) goes above 0.75 the table doubles in size, which keeps
the chains short, so get / put / remove are O(1) on average.
"""


class HashMap:
    LOAD_FACTOR = 0.75

    def __init__(self, capacity=16):
        self._buckets = [[] for _ in range(capacity)]
        self._size = 0

    def _index(self, key):
        return hash(key) % len(self._buckets)

    def put(self, key, value):
        bucket = self._buckets[self._index(key)]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)  # update existing key
                return
        bucket.append((key, value))
        self._size += 1
        if self._size / len(self._buckets) > self.LOAD_FACTOR:
            self._resize()

    def get(self, key, default=None):
        for k, v in self._buckets[self._index(key)]:
            if k == key:
                return v
        return default

    def remove(self, key):
        bucket = self._buckets[self._index(key)]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket.pop(i)
                self._size -= 1
                return True
        return False

    def _resize(self):
        old_items = list(self.items())
        self._buckets = [[] for _ in range(len(self._buckets) * 2)]
        self._size = 0
        for k, v in old_items:
            self.put(k, v)

    def keys(self):
        for bucket in self._buckets:
            for k, _ in bucket:
                yield k

    def values(self):
        for bucket in self._buckets:
            for _, v in bucket:
                yield v

    def items(self):
        for bucket in self._buckets:
            for pair in bucket:
                yield pair

    def __contains__(self, key):
        sentinel = object()
        return self.get(key, sentinel) is not sentinel

    def __getitem__(self, key):
        sentinel = object()
        value = self.get(key, sentinel)
        if value is sentinel:
            raise KeyError(key)
        return value

    def __setitem__(self, key, value):
        self.put(key, value)

    def __len__(self):
        return self._size

    def __iter__(self):
        return self.keys()
