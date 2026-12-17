"""MusicLibrary - ties all the data structures together and saves to JSON.

  songs        HashMap  song id   -> Song        O(1) lookup
  playlists    HashMap  name      -> Playlist    O(1) lookup
  history      Stack    newest listen on top
  search_index Trie     title / artist prefixes  -> song ids
"""
import json
import os
from datetime import datetime

from data_structures import HashMap, Stack, Trie, merge_sort, top_k
from models import Song, Playlist

HISTORY_LIMIT = 200

SORT_KEYS = {
    "title": lambda s: s.title.lower(),
    "artist": lambda s: (s.artist.lower(), s.title.lower()),
    "duration": lambda s: s.duration,
    "plays": lambda s: s.play_count,
}


class MusicLibrary:
    def __init__(self, path=None):
        self.path = path
        self.songs = HashMap()
        self.playlists = HashMap()
        self.history = Stack(limit=HISTORY_LIMIT)
        self.search_index = Trie()
        self.next_id = 1
        self.play_seq = 0
        self.total_listen_seconds = 0

    # ================= songs =================
    def add_song(self, title, artist, genre="Unknown", duration=180):
        song = Song(self.next_id, title.strip(), artist.strip(),
                    genre.strip() or "Unknown", int(duration))
        self.next_id += 1
        self._register(song)
        return song

    def _register(self, song):
        self.songs.put(song.id, song)
        self.search_index.insert_text(song.title, song.id)
        self.search_index.insert_text(song.artist, song.id)

    def get_song(self, song_id):
        return self.songs.get(song_id)

    def delete_song(self, song_id):
        song = self.songs.get(song_id)
        if song is None:
            return False
        for pl in self.playlists.values():
            pl.remove_song(song_id)
        self.search_index.remove_text(song.title, song_id)
        self.search_index.remove_text(song.artist, song_id)
        self.songs.remove(song_id)
        return True

    def search(self, prefix):
        """Songs whose title or artist has a word starting with `prefix`."""
        ids = self.search_index.starts_with(prefix)
        found = [self.songs.get(i) for i in ids if i in self.songs]
        return merge_sort(found, key=SORT_KEYS["title"])

    def all_songs(self, sort_by="title", descending=False):
        return merge_sort(self.songs.values(), key=SORT_KEYS[sort_by], reverse=descending)

    # ================= playlists =================
    def create_playlist(self, name):
        name = name.strip()
        if not name or name in self.playlists:
            return None
        pl = Playlist(name)
        self.playlists.put(name, pl)
        return pl

    def get_playlist(self, name):
        return self.playlists.get(name)

    def delete_playlist(self, name):
        return self.playlists.remove(name)

    def rename_playlist(self, old, new):
        new = new.strip()
        pl = self.playlists.get(old)
        if pl is None or not new or new in self.playlists:
            return False
        self.playlists.remove(old)
        pl.name = new
        self.playlists.put(new, pl)
        return True

    def playlist_list(self):
        return merge_sort(self.playlists.values(), key=lambda p: p.name.lower())

    # ================= listening =================
    def record_play(self, song_id, playlist_name=None):
        song = self.songs.get(song_id)
        if song is None:
            return
        self.play_seq += 1
        song.play_count += 1
        song.last_played = self.play_seq
        self.total_listen_seconds += song.duration
        pl = self.playlists.get(playlist_name) if playlist_name else None
        if pl is not None:
            pl.record_play(song_id, self.play_seq)
        self.history.push({
            "song_id": song_id,
            "playlist": playlist_name,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })

    def recent_history(self, n=20):
        """Newest first, skipping songs that were deleted."""
        result = []
        for entry in self.history:
            song = self.songs.get(entry["song_id"])
            if song is not None:
                result.append((song, entry))
                if len(result) == n:
                    break
        return result

    def clear_history(self):
        self.history.clear()

    def top_songs(self, k=5):
        pairs = [((s.play_count, s.last_played), s) for s in self.songs.values() if s.play_count > 0]
        return [song for _, song in top_k(pairs, k)]

    def top_artists(self, k=5):
        plays = HashMap()
        for s in self.songs.values():
            if s.play_count:
                plays.put(s.artist, plays.get(s.artist, 0) + s.play_count)
        return [(artist, count) for count, artist in top_k([(c, a) for a, c in plays.items()], k)]

    def top_genres(self, k=3):
        plays = HashMap()
        for s in self.songs.values():
            if s.play_count:
                plays.put(s.genre, plays.get(s.genre, 0) + s.play_count)
        return [(genre, count) for count, genre in top_k([(c, g) for g, c in plays.items()], k)]

    # ================= saving / loading =================
    def to_dict(self):
        return {
            "next_id": self.next_id,
            "play_seq": self.play_seq,
            "total_listen_seconds": self.total_listen_seconds,
            "songs": [s.to_dict() for s in self.all_songs("title")],
            "playlists": [p.to_dict() for p in self.playlist_list()],
            "history": self.history.bottom_to_top(),
        }

    def save(self):
        if not self.path:
            return
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)
        os.replace(tmp, self.path)  # write-then-rename so a crash can't corrupt the file

    @classmethod
    def load(cls, path):
        lib = cls(path)
        if not os.path.exists(path):
            lib.seed_demo_data()
            lib.save()
            return lib
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for d in data.get("songs", []):
            lib._register(Song.from_dict(d))
        for d in data.get("playlists", []):
            pl = Playlist.from_dict(d)
            lib.playlists.put(pl.name, pl)
        for entry in data.get("history", []):
            lib.history.push(entry)
        lib.next_id = data.get("next_id", len(lib.songs) + 1)
        lib.play_seq = data.get("play_seq", 0)
        lib.total_listen_seconds = data.get("total_listen_seconds", 0)
        return lib

    def seed_demo_data(self):
        """Sample songs so the app is not empty on the first run."""
        demo = [
            ("Midnight Drive", "Neon Harbor", "Synthwave", 214),
            ("City of Glass", "Neon Harbor", "Synthwave", 198),
            ("Paper Planes Home", "The Quiet Owls", "Indie", 187),
            ("Rainy Window", "Lofi Lane", "Lo-fi", 142),
            ("Coffee at Dawn", "Lofi Lane", "Lo-fi", 156),
            ("Golden Hour", "Sunset Avenue", "Pop", 203),
            ("Thunder Road Run", "Iron Pulse", "Rock", 245),
            ("Electric Heartbeat", "Iron Pulse", "Rock", 231),
            ("Monsoon Melody", "Kaveri Strings", "Classical", 312),
            ("Temple Bells", "Kaveri Strings", "Classical", 276),
            ("Dance Till Sunrise", "Sunset Avenue", "Pop", 189),
            ("Lost in Lights", "The Quiet Owls", "Indie", 222),
        ]
        ids = [self.add_song(*row).id for row in demo]
        chill = self.create_playlist("Chill Vibes")
        for i in (3, 4, 2, 11, 8):
            chill.add_song(ids[i])
        workout = self.create_playlist("Workout")
        for i in (6, 7, 0, 10, 5):
            workout.add_song(ids[i])
