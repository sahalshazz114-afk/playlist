"""Queue (FIFO) built on linked nodes - the "Up Next" queue in the player.
Songs you add to the queue play in the order you added them.

enqueue / dequeue / peek : O(1)
"""


class _QNode:
    __slots__ = ("value", "next")

    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    def __init__(self):
        self._front = None
        self._rear = None
        self._size = 0

    def enqueue(self, value):
        node = _QNode(value)
        if self._rear is None:
            self._front = self._rear = node
        else:
            self._rear.next = node
            self._rear = node
        self._size += 1

    def dequeue(self):
        if self._front is None:
            raise IndexError("dequeue from empty queue")
        node = self._front
        self._front = node.next
        if self._front is None:
            self._rear = None
        self._size -= 1
        return node.value

    def peek(self):
        if self._front is None:
            raise IndexError("peek from empty queue")
        return self._front.value

    def is_empty(self):
        return self._size == 0

    def __len__(self):
        return self._size

    def __iter__(self):
        current = self._front
        while current:
            yield current.value
            current = current.next
