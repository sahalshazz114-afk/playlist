"""Doubly linked list - stores the songs of a playlist in order.

Why a doubly linked list?
  * next / previous song is O(1) (just follow a pointer)
  * adding a song at the end is O(1) (we keep a tail pointer)
  * removing a song we already hold a node for is O(1)
"""


class Node:
    __slots__ = ("value", "prev", "next")

    def __init__(self, value):
        self.value = value
        self.prev = None
        self.next = None


class DoublyLinkedList:
    def __init__(self, iterable=None):
        self.head = None
        self.tail = None
        self._size = 0
        if iterable:
            for item in iterable:
                self.append(item)

    # ---------- insertion ----------
    def append(self, value):
        """Add at the end. O(1)"""
        node = Node(value)
        if self.tail is None:
            self.head = self.tail = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node
        self._size += 1
        return node

    def prepend(self, value):
        """Add at the start. O(1)"""
        node = Node(value)
        if self.head is None:
            self.head = self.tail = node
        else:
            node.next = self.head
            self.head.prev = node
            self.head = node
        self._size += 1
        return node

    def insert_at(self, index, value):
        """Insert so the value ends up at position `index` (0-based). O(n)"""
        if index <= 0:
            return self.prepend(value)
        if index >= self._size:
            return self.append(value)
        after = self.node_at(index)
        node = Node(value)
        node.prev = after.prev
        node.next = after
        after.prev.next = node
        after.prev = node
        self._size += 1
        return node

    # ---------- removal ----------
    def remove_node(self, node):
        """Unlink a node we already have. O(1)"""
        if node.prev:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.prev = node.prev
        else:
            self.tail = node.prev
        node.prev = node.next = None
        self._size -= 1
        return node.value

    def remove(self, value):
        """Remove the first node holding `value`. O(n). Returns True if removed."""
        node = self.find(value)
        if node is None:
            return False
        self.remove_node(node)
        return True

    # ---------- lookup ----------
    def find(self, value):
        """Linear search. O(n)"""
        current = self.head
        while current:
            if current.value == value:
                return current
            current = current.next
        return None

    def node_at(self, index):
        """Walk from whichever end is closer. O(n)"""
        if index < 0 or index >= self._size:
            raise IndexError("list index out of range")
        if index < self._size // 2:
            current = self.head
            for _ in range(index):
                current = current.next
        else:
            current = self.tail
            for _ in range(self._size - 1 - index):
                current = current.prev
        return current

    def index_of(self, value):
        current, i = self.head, 0
        while current:
            if current.value == value:
                return i
            current, i = current.next, i + 1
        return -1

    def move(self, from_index, to_index):
        """Move an item to a new position (used to reorder a playlist). O(n)"""
        node = self.node_at(from_index)
        value = self.remove_node(node)
        self.insert_at(to_index, value)

    # ---------- python helpers ----------
    def __iter__(self):
        current = self.head
        while current:
            yield current.value
            current = current.next

    def __len__(self):
        return self._size

    def __contains__(self, value):
        return self.find(value) is not None

    def to_list(self):
        return list(self)

    def __repr__(self):
        return " <-> ".join(str(v) for v in self) or "(empty)"
