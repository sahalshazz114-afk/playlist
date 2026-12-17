"""Song and Playlist.

The favourite feature lives in Playlist:
  * every playlist remembers how many times YOU played each song in it
    (a HashMap: song_id -> play count)
  * when the playlist is opened, a MaxHeap ranks the songs by
    (play count, most recently played) and songs played at least
    FAVOURITE_THRESHOLD times move to the front - so your favourite
    plays first.
"""
from data_structures import DoublyLinkedList, HashMap, top_k

FAVOURITE_THRESHOLD = 3  # plays needed in a playlist before a song counts as a favourite


class Song:
    def __init__(self, song_id, title, artist, genre="Unknown", duration=180,
                 play_count=0, last_played=0):
        self.id = song_id
        self.title = title
        self.artist = artist
        self.genre = genre
        self.duration = duration        # seconds
        self.play_count = play_count    # plays across the whole app
        self.last_played = last_played  # play sequence number (bigger = more recent)

    @property
    def duration_str(self):
        return f"{self.duration // 60}:{self.duration % 60:02d}"

    def to_dict(self):
        return {
            "id": self.id, "title": self.title, "artist": self.artist,
            "genre": self.genre, "duration": self.duration,
            "play_count": self.play_count, "last_played": self.last_played,
        }

    @classmethod
    def from_dict(cls, d):
        return cls(d["id"], d["title"], d["artist"], d.get("genre", "Unknown"),
                   d.get("duration", 180), d.get("play_count", 0), d.get("last_played", 0))

    def __str__(self):
        return f"{self.title} - {self.artist} ({self.duration_str})"


class Playlist:
    def __init__(self, name):
        self.name = name
        self.songs = DoublyLinkedList()  # song ids in the order the user arranged them
        self.play_counts = HashMap()     # song id -> plays inside this playlist
        self.last_played = HashMap()     # song id -> play sequence number

    # ---------- editing ----------
    def add_song(self, song_id):
        if song_id in self.songs:
            return False
        self.songs.append(song_id)
        return True

    def remove_song(self, song_id):
        removed = self.songs.remove(song_id)
        if removed:
            self.play_counts.remove(song_id)
            self.last_played.remove(song_id)
        return removed

    def move_song(self, from_pos, to_pos):
        """Positions are 1-based, as shown to the user."""
        self.songs.move(from_pos - 1, to_pos - 1)

    def __len__(self):
        return len(self.songs)

    # ---------- listening ----------
    def record_play(self, song_id, seq):
        self.play_counts.put(song_id, self.play_counts.get(song_id, 0) + 1)
        self.last_played.put(song_id, seq)

    def count(self, song_id):
        return self.play_counts.get(song_id, 0)

    def ranking(self):
        """Every played song, most played first: [(song_id, count), ...].
        Ties go to the song played most recently."""
        pairs = [((self.count(sid), self.last_played.get(sid, 0)), sid)
                 for sid in self.songs if self.count(sid) > 0]
        return [(sid, priority[0]) for priority, sid in top_k(pairs)]

    def favourites(self, threshold=FAVOURITE_THRESHOLD):
        return [sid for sid, c in self.ranking() if c >= threshold]

    def favourite(self, threshold=FAVOURITE_THRESHOLD):
        favs = self.favourites(threshold)
        return favs[0] if favs else None

    def smart_order(self, threshold=FAVOURITE_THRESHOLD):
        """The order used when the playlist is opened:
        favourites first (most played first), then the rest in your own order."""
        favs = self.favourites(threshold)
        is_fav = HashMap()
        for sid in favs:
            is_fav.put(sid, True)
        return favs + [sid for sid in self.songs if sid not in is_fav]

    # ---------- saving ----------
    def to_dict(self):
        return {
            "name": self.name,
            "songs": self.songs.to_list(),
            "play_counts": {str(k): v for k, v in self.play_counts.items()},
            "last_played": {str(k): v for k, v in self.last_played.items()},
        }

    @classmethod
    def from_dict(cls, d):
        pl = cls(d["name"])
        for sid in d.get("songs", []):
            pl.songs.append(sid)
        for k, v in d.get("play_counts", {}).items():
            pl.play_counts.put(int(k), v)
        for k, v in d.get("last_played", {}).items():
            pl.last_played.put(int(k), v)
        return pl
