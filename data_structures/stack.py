"""Stack (LIFO) - listening history. The last song played is on top,
so "recently played" is just reading from the top down.

push / pop / peek : O(1)
"""


class Stack:
    def __init__(self, limit=None):
        self._items = []
        self.limit = limit  # keep only the newest `limit` entries

    def push(self, item):
        self._items.append(item)
        if self.limit is not None and len(self._items) > self.limit:
            self._items.pop(0)  # forget the oldest entry

    def pop(self):
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self):
        if not self._items:
            raise IndexError("peek from empty stack")
        return self._items[-1]

    def is_empty(self):
        return not self._items

    def clear(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def __iter__(self):
        """Iterate from top (newest) to bottom (oldest)."""
        return reversed(self._items)

    def bottom_to_top(self):
        """Oldest first - used when saving to a file."""
        return list(self._items)
