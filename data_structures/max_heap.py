"""Max-heap (binary heap stored in an array) - finds the most played songs.

Each entry is (priority, value). The entry with the biggest priority is
always at index 0.
  parent of i = (i - 1) // 2,  children of i = 2i + 1 and 2i + 2

  push / pop : O(log n)
  peek       : O(1)
  build from a list (heapify) : O(n)
"""


class MaxHeap:
    def __init__(self, items=None):
        self._data = list(items) if items else []
        # heapify: sift down every non-leaf node, from the last one up
        for i in range(len(self._data) // 2 - 1, -1, -1):
            self._sift_down(i)

    def push(self, priority, value):
        self._data.append((priority, value))
        self._sift_up(len(self._data) - 1)

    def pop(self):
        if not self._data:
            raise IndexError("pop from empty heap")
        self._swap(0, len(self._data) - 1)
        top = self._data.pop()
        if self._data:
            self._sift_down(0)
        return top

    def peek(self):
        if not self._data:
            raise IndexError("peek from empty heap")
        return self._data[0]

    def is_empty(self):
        return not self._data

    def __len__(self):
        return len(self._data)

    # ---------- internals ----------
    def _swap(self, i, j):
        self._data[i], self._data[j] = self._data[j], self._data[i]

    def _sift_up(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self._data[i][0] > self._data[parent][0]:
                self._swap(i, parent)
                i = parent
            else:
                break

    def _sift_down(self, i):
        n = len(self._data)
        while True:
            left, right, largest = 2 * i + 1, 2 * i + 2, i
            if left < n and self._data[left][0] > self._data[largest][0]:
                largest = left
            if right < n and self._data[right][0] > self._data[largest][0]:
                largest = right
            if largest == i:
                break
            self._swap(i, largest)
            i = largest


def top_k(pairs, k=None):
    """Return the k highest (priority, value) pairs, biggest first.
    O(n + k log n): heapify once, then pop k times."""
    heap = MaxHeap(pairs)
    count = len(heap) if k is None else min(k, len(heap))
    return [heap.pop() for _ in range(count)]
