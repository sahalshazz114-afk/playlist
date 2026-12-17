"""Trie (prefix tree) - search songs by typing the start of a word.

Every word position of a title / artist is indexed, so typing "lig"
finds "City Lights", and "city l" finds it too.

insert / remove : O(L)          L = length of the text
search prefix   : O(P + M)      P = prefix length, M = nodes under the prefix
"""


class _TrieNode:
    __slots__ = ("children", "values")

    def __init__(self):
        self.children = {}
        self.values = set()  # song ids whose indexed text ends here


class Trie:
    def __init__(self):
        self.root = _TrieNode()

    @staticmethod
    def _normalize(text):
        return " ".join(text.lower().split())

    def insert(self, key, value):
        node = self.root
        for ch in self._normalize(key):
            node = node.children.setdefault(ch, _TrieNode())
        node.values.add(value)

    def remove(self, key, value):
        node = self.root
        for ch in self._normalize(key):
            node = node.children.get(ch)
            if node is None:
                return
        node.values.discard(value)

    def insert_text(self, text, value):
        """Index the text starting at every word: 'a b c' -> 'a b c', 'b c', 'c'."""
        words = self._normalize(text).split()
        for i in range(len(words)):
            self.insert(" ".join(words[i:]), value)

    def remove_text(self, text, value):
        words = self._normalize(text).split()
        for i in range(len(words)):
            self.remove(" ".join(words[i:]), value)

    def starts_with(self, prefix):
        """All values stored under `prefix` (depth-first search), no duplicates."""
        node = self.root
        for ch in self._normalize(prefix):
            node = node.children.get(ch)
            if node is None:
                return []
        found, seen, stack = [], set(), [node]
        while stack:
            current = stack.pop()
            for v in current.values:
                if v not in seen:
                    seen.add(v)
                    found.append(v)
            stack.extend(current.children.values())
        return found
