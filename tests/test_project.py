"""Run from the project folder:  python -m unittest discover -s tests -v"""
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_structures import (DoublyLinkedList, HashMap, MaxHeap, Queue, Stack, Trie,
                             fisher_yates_shuffle, merge_sort, top_k)
from library import MusicLibrary
from player import PlaySession


class TestDataStructures(unittest.TestCase):
    def test_linked_list(self):
        ll = DoublyLinkedList([1, 2, 3])
        ll.prepend(0)
        ll.insert_at(2, 9)
        self.assertEqual(ll.to_list(), [0, 1, 9, 2, 3])
        self.assertTrue(ll.remove(9))
        ll.move(0, 3)
        self.assertEqual(ll.to_list(), [1, 2, 3, 0])
        self.assertEqual(ll.tail.prev.value, 3)
        self.assertEqual(len(ll), 4)

    def test_hash_map_resize(self):
        m = HashMap(capacity=2)
        for i in range(100):
            m.put(i, i * i)
        self.assertEqual(len(m), 100)
        self.assertEqual(m.get(7), 49)
        self.assertTrue(m.remove(7))
        self.assertNotIn(7, m)

    def test_heap(self):
        h = MaxHeap([(3, "c"), (1, "a"), (5, "e")])
        h.push(4, "d")
        self.assertEqual([h.pop()[1] for _ in range(4)], ["e", "d", "c", "a"])
        self.assertEqual(top_k([(2, "x"), (9, "y"), (5, "z")], 2), [(9, "y"), (5, "z")])

    def test_stack_and_queue(self):
        s = Stack(limit=3)
        for i in range(5):
            s.push(i)
        self.assertEqual(list(s), [4, 3, 2])
        q = Queue()
        for i in range(3):
            q.enqueue(i)
        self.assertEqual([q.dequeue() for _ in range(3)], [0, 1, 2])

    def test_trie(self):
        t = Trie()
        t.insert_text("City of Glass", 1)
        t.insert_text("City Lights", 2)
        self.assertEqual(sorted(t.starts_with("city")), [1, 2])
        self.assertEqual(t.starts_with("gla"), [1])
        t.remove_text("City Lights", 2)
        self.assertEqual(t.starts_with("lig"), [])

    def test_sorting(self):
        data = [5, 3, 8, 1, 9, 2]
        self.assertEqual(merge_sort(data), sorted(data))
        self.assertEqual(merge_sort(data, reverse=True), sorted(data, reverse=True))
        shuffled = fisher_yates_shuffle(list(data), random.Random(1))
        self.assertEqual(sorted(shuffled), sorted(data))


class TestFavouriteFeature(unittest.TestCase):
    def setUp(self):
        self.lib = MusicLibrary()
        self.a = self.lib.add_song("Alpha", "X").id
        self.b = self.lib.add_song("Bravo", "Y").id
        self.c = self.lib.add_song("Charlie", "Z").id
        self.pl = self.lib.create_playlist("Mix")
        for sid in (self.a, self.b, self.c):
            self.pl.add_song(sid)

    def test_most_played_song_plays_first(self):
        for _ in range(4):
            self.lib.record_play(self.c, "Mix")
        self.lib.record_play(self.a, "Mix")
        self.assertEqual(self.pl.favourite(), self.c)
        self.assertEqual(self.pl.smart_order(), [self.c, self.a, self.b])
        session = PlaySession(self.lib, self.pl)
        self.assertEqual(session.start().id, self.c)

    def test_below_threshold_keeps_normal_order(self):
        self.lib.record_play(self.c, "Mix")
        self.assertIsNone(self.pl.favourite())
        self.assertEqual(self.pl.smart_order(), [self.a, self.b, self.c])

    def test_tie_goes_to_most_recent(self):
        for _ in range(3):
            self.lib.record_play(self.a, "Mix")
        for _ in range(3):
            self.lib.record_play(self.b, "Mix")
        self.assertEqual(self.pl.favourites(), [self.b, self.a])

    def test_player_queue_back_repeat(self):
        s = PlaySession(self.lib, self.pl)
        s.start()
        s.enqueue(self.c)
        self.assertEqual(s.next().id, self.c)   # queued song first
        self.assertEqual(s.back().id, self.a)   # back to where we were
        self.assertEqual(s.next().id, self.b)
        self.assertEqual(s.next().id, self.c)
        self.assertIsNone(s.next())             # end without repeat
        s.toggle_repeat()
        self.assertEqual(s.next().id, self.a)   # wraps around

    def test_history_and_save_load(self):
        self.lib.record_play(self.a, "Mix")
        self.lib.record_play(self.b, "Mix")
        self.assertEqual([s.id for s, _ in self.lib.recent_history()], [self.b, self.a])
        with tempfile.TemporaryDirectory() as d:
            self.lib.path = os.path.join(d, "lib.json")
            self.lib.save()
            loaded = MusicLibrary.load(self.lib.path)
        self.assertEqual(loaded.get_playlist("Mix").count(self.a), 1)
        self.assertEqual(len(loaded.history), 2)
        self.assertEqual(loaded.search("cha")[0].title, "Charlie")

    def test_delete_song_removes_from_playlists(self):
        self.lib.delete_song(self.b)
        self.assertEqual(self.pl.songs.to_list(), [self.a, self.c])
        self.assertEqual(self.lib.search("bravo"), [])


if __name__ == "__main__":
    unittest.main()
