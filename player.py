"""PlaySession - plays one playlist.

  order     DoublyLinkedList  the play order (favourites first), next/back = O(1)
  up_next   Queue             songs the user queued, played before the next one in order
  shuffle   Fisher-Yates      shuffles everything except the current song
  repeat    wraps from the tail back to the head (circular traversal)
"""
import random

from data_structures import DoublyLinkedList, Queue, fisher_yates_shuffle


class PlaySession:
    def __init__(self, library, playlist, rng=None):
        self.library = library
        self.playlist = playlist
        self.rng = rng or random.Random()
        self.order = DoublyLinkedList(playlist.smart_order())
        self.node = self.order.head
        self.up_next = Queue()
        self.from_queue = None  # song id when the current song came from the queue
        self.shuffle = False
        self.repeat = False

    @property
    def current_id(self):
        if self.from_queue is not None:
            return self.from_queue
        return self.node.value if self.node else None

    def current_song(self):
        cid = self.current_id
        return self.library.get_song(cid) if cid is not None else None

    def _play(self):
        sid = self.current_id
        in_playlist = sid in self.playlist.songs
        self.library.record_play(sid, self.playlist.name if in_playlist else None)
        return self.library.get_song(sid)

    def start(self, song_id=None):
        """Start playing. Normally from the head (your favourite); pass song_id to start from a chosen song."""
        if song_id is not None:
            node = self.order.find(song_id)
            if node is not None:
                self.node = node
        return self._play() if self.node else None

    def next(self):
        if not self.up_next.is_empty():
            self.from_queue = self.up_next.dequeue()
            return self._play()
        self.from_queue = None
        nxt = self.node.next
        if nxt is None and self.repeat:
            nxt = self.order.head
        if nxt is None:
            return None  # end of playlist
        self.node = nxt
        return self._play()

    def back(self):
        if self.from_queue is not None:
            self.from_queue = None  # go back to the song that was playing before the queue
            return self._play()
        prv = self.node.prev
        if prv is None and self.repeat:
            prv = self.order.tail
        if prv is None:
            return None
        self.node = prv
        return self._play()

    def enqueue(self, song_id):
        self.up_next.enqueue(song_id)

    def toggle_shuffle(self):
        self.shuffle = not self.shuffle
        cur = self.node.value
        if self.shuffle:
            rest = [sid for sid in self.order if sid != cur]
            ids = [cur] + fisher_yates_shuffle(rest, self.rng)
        else:
            ids = self.playlist.smart_order()
        self.order = DoublyLinkedList(ids)
        self.node = self.order.find(cur)
        return self.shuffle

    def toggle_repeat(self):
        self.repeat = not self.repeat
        return self.repeat

    def position(self):
        return self.order.index_of(self.node.value) + 1, len(self.order)

    def upcoming(self, n=3):
        """What plays next: queued songs first, then the playlist order."""
        result = []
        for sid in self.up_next:
            if len(result) == n:
                return result
            result.append(sid)
        node = self.node.next
        while node and len(result) < n:
            result.append(node.value)
            node = node.next
        if self.repeat and len(result) < n:
            node = self.order.head
            while node and len(result) < n:
                result.append(node.value)
                node = node.next
        return result
