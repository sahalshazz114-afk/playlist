"""Music Playlist & Listening History - console app.

Run:  python main.py
Data is saved in data/library.json after every change.
"""
import os
import sys

from library import MusicLibrary
from models import FAVOURITE_THRESHOLD
from player import PlaySession

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "library.json")
STAR = "*"


# ======================= input helpers =======================
def header(title):
    print("\n" + "=" * 52)
    print(f"  {title}")
    print("=" * 52)


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        print()
        return "0"


def ask_int(prompt, low, high, allow_blank=False):
    while True:
        raw = ask(prompt)
        if allow_blank and raw == "":
            return None
        if raw.isdigit() and low <= int(raw) <= high:
            return int(raw)
        print(f"  Please enter a number from {low} to {high}.")


def fmt_time(seconds):
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m {s}s" if h else f"{m}m {s}s"


def print_songs(songs, extra=None):
    if not songs:
        print("  (no songs)")
        return
    for i, s in enumerate(songs, 1):
        tail = f"  {extra(s)}" if extra else ""
        print(f"  {i:>2}. {s.title:<22} {s.artist:<16} {s.genre:<10} {s.duration_str:>5}{tail}")


def pick_song(lib, prompt="Search song (title/artist): "):
    """Search with the Trie, then let the user choose one result."""
    query = ask(prompt)
    if not query:
        return None
    results = lib.search(query)
    if not results:
        print("  No songs found.")
        return None
    print_songs(results)
    choice = ask_int("  Choose number (blank to cancel): ", 1, len(results), allow_blank=True)
    return results[choice - 1] if choice else None


# ======================= library =======================
def library_menu(lib):
    sorts = {"1": ("title", False), "2": ("artist", False),
             "3": ("duration", False), "4": ("plays", True)}
    header("All Songs")
    print("  Sort by: 1) Title  2) Artist  3) Duration  4) Most played")
    sort_by, desc = sorts.get(ask("  > "), ("title", False))
    print(f"\n  Sorted by {sort_by} (merge sort):")
    print_songs(lib.all_songs(sort_by, desc), extra=lambda s: f"plays: {s.play_count}")


def add_song_menu(lib):
    header("Add Song")
    title = ask("  Title : ")
    artist = ask("  Artist: ")
    if not title or not artist:
        print("  Title and artist are required.")
        return
    genre = ask("  Genre : ") or "Unknown"
    raw = ask("  Duration (m:ss or seconds, blank = 3:00): ")
    try:
        if ":" in raw:
            m, s = raw.split(":")
            duration = int(m) * 60 + int(s)
        else:
            duration = int(raw) if raw else 180
        if duration <= 0:
            raise ValueError
    except ValueError:
        print("  Invalid duration, using 3:00.")
        duration = 180
    song = lib.add_song(title, artist, genre, duration)
    print(f"  Added: {song}")


def delete_song_menu(lib):
    header("Delete Song")
    song = pick_song(lib)
    if song and ask(f"  Delete '{song.title}' from the library and all playlists? (y/n): ").lower() == "y":
        lib.delete_song(song.id)
        print("  Deleted.")


def search_menu(lib):
    header("Search")
    query = ask("  Type the start of a title or artist: ")
    if query:
        results = lib.search(query)
        print(f"\n  {len(results)} result(s) for '{query}' (Trie prefix search):")
        print_songs(results, extra=lambda s: f"plays: {s.play_count}")


# ======================= playlists =======================
def playlists_menu(lib):
    while True:
        header("Playlists")
        pls = lib.playlist_list()
        for i, pl in enumerate(pls, 1):
            fav = pl.favourite()
            fav_txt = f"  {STAR} fav: {lib.get_song(fav).title}" if fav else ""
            print(f"  {i}. {pl.name} ({len(pl)} songs){fav_txt}")
        if not pls:
            print("  (no playlists yet)")
        print("\n  [number] open   c) create   0) back")
        choice = ask("  > ").lower()
        if choice == "0":
            return
        if choice == "c":
            name = ask("  Playlist name: ")
            print("  Created." if lib.create_playlist(name) else "  Name empty or already used.")
            lib.save()
        elif choice.isdigit() and 1 <= int(choice) <= len(pls):
            open_playlist(lib, pls[int(choice) - 1])
            lib.save()


def show_playlist(lib, pl):
    header(f"Playlist: {pl.name}")
    if len(pl) == 0:
        print("  (empty - add some songs)")
        return
    fav = pl.favourite()
    if fav:
        print(f"  {STAR} Your favourite here: {lib.get_song(fav).title} "
              f"({pl.count(fav)} plays) - it plays first!\n")
    print("  Play order (favourites first, then your order):")
    favs = set(pl.favourites())
    for i, sid in enumerate(pl.smart_order(), 1):
        s = lib.get_song(sid)
        mark = STAR if sid in favs else " "
        print(f"  {mark}{i:>2}. {s.title:<22} {s.artist:<16} {s.duration_str:>5}  plays: {pl.count(sid)}")


def open_playlist(lib, pl):
    while True:
        show_playlist(lib, pl)
        print("\n  1) Play  2) Add song  3) Remove song  4) Move song (your order)")
        print("  5) Favourites ranking  6) Rename  7) Delete playlist  0) Back")
        choice = ask("  > ")
        if choice == "0":
            return
        if choice == "1":
            play(lib, pl)
        elif choice == "2":
            song = pick_song(lib)
            if song:
                print("  Added." if pl.add_song(song.id) else "  Already in this playlist.")
        elif choice == "3" and len(pl):
            order = pl.songs.to_list()
            print_songs([lib.get_song(s) for s in order])
            n = ask_int("  Remove which number (blank to cancel): ", 1, len(order), allow_blank=True)
            if n:
                pl.remove_song(order[n - 1])
                print("  Removed.")
        elif choice == "4" and len(pl) > 1:
            print("  Your order:")
            print_songs([lib.get_song(s) for s in pl.songs])
            a = ask_int("  Move number: ", 1, len(pl))
            b = ask_int("  To position: ", 1, len(pl))
            pl.move_song(a, b)
            print("  Moved.")
        elif choice == "5":
            ranking = pl.ranking()
            print("\n  Most played in this playlist (max-heap):")
            if not ranking:
                print("  (nothing played yet)")
            for i, (sid, c) in enumerate(ranking, 1):
                tag = f"  {STAR} favourite" if c >= FAVOURITE_THRESHOLD else ""
                print(f"  {i}. {lib.get_song(sid).title:<22} {c} plays{tag}")
            print(f"  (a song becomes a favourite after {FAVOURITE_THRESHOLD} plays)")
        elif choice == "6":
            new = ask("  New name: ")
            print("  Renamed." if lib.rename_playlist(pl.name, new) else "  Name empty or already used.")
        elif choice == "7":
            if ask(f"  Delete playlist '{pl.name}'? (y/n): ").lower() == "y":
                lib.delete_playlist(pl.name)
                print("  Deleted.")
                return
        lib.save()


def play(lib, pl):
    if len(pl) == 0:
        print("  Playlist is empty.")
        return
    session = PlaySession(lib, pl)
    fav = pl.favourite()
    if fav:
        print(f"\n  {STAR} Starting with your favourite: {lib.get_song(fav).title}")
    session.start()
    while True:
        song = session.current_song()
        pos, total = session.position()
        src = " (from queue)" if session.from_queue is not None else f" [{pos}/{total}]"
        mark = f" {STAR}" if song.id in pl.favourites() else ""
        modes = f"shuffle: {'on' if session.shuffle else 'off'}  repeat: {'on' if session.repeat else 'off'}"
        print(f"\n  >> Now playing{src}: {song}{mark}")
        print(f"     plays in this playlist: {pl.count(song.id)}   |   {modes}")
        nxt = [lib.get_song(s).title for s in session.upcoming(3)]
        print(f"     up next: {', '.join(nxt) if nxt else '(end)'}")
        cmd = ask("  [n]ext  [b]ack  [q]ueue a song  [s]huffle  [r]epeat  [x] stop > ").lower()
        if cmd in ("n", ""):
            if session.next() is None:
                print("\n  End of playlist.")
                break
        elif cmd == "b":
            if session.back() is None:
                print("  This is the first song.")
        elif cmd == "q":
            queued = pick_song(lib, "  Search song to queue: ")
            if queued:
                session.enqueue(queued.id)
                print(f"  Queued: {queued.title}")
        elif cmd == "s":
            print(f"  Shuffle {'on' if session.toggle_shuffle() else 'off'}.")
        elif cmd == "r":
            print(f"  Repeat {'on' if session.toggle_repeat() else 'off'}.")
        elif cmd in ("x", "0"):
            break
        lib.save()
    lib.save()


# ======================= history & stats =======================
def history_menu(lib):
    header("Listening History (most recent first)")
    recent = lib.recent_history(20)
    if not recent:
        print("  Nothing played yet.")
        return
    for i, (song, entry) in enumerate(recent, 1):
        where = f"in {entry['playlist']}" if entry.get("playlist") else "from queue"
        print(f"  {i:>2}. {entry['time']}  {song.title:<22} {song.artist:<16} {where}")
    print(f"\n  Showing {len(recent)} of {len(lib.history)} saved listens.")
    if ask("  Clear history? (y/n): ").lower() == "y":
        lib.clear_history()
        print("  History cleared.")


def stats_menu(lib):
    header("Stats & Top Charts")
    total_plays = sum(s.play_count for s in lib.songs.values())
    print(f"  Songs: {len(lib.songs)}   Playlists: {len(lib.playlists)}   Total plays: {total_plays}")
    print(f"  Total listening time: {fmt_time(lib.total_listen_seconds)}")
    print("\n  Top 5 songs:")
    top = lib.top_songs(5)
    if not top:
        print("  (nothing played yet)")
    for i, s in enumerate(top, 1):
        print(f"  {i}. {s.title:<22} {s.artist:<16} {s.play_count} plays")
    print("\n  Top artists:")
    for i, (artist, c) in enumerate(lib.top_artists(5), 1):
        print(f"  {i}. {artist:<22} {c} plays")
    genres = lib.top_genres(3)
    if genres:
        print("\n  Favourite genres: " + ", ".join(f"{g} ({c})" for g, c in genres))


# ======================= main =======================
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lib = MusicLibrary.load(DATA_FILE)
    actions = {
        "1": library_menu, "2": add_song_menu, "3": delete_song_menu, "4": search_menu,
        "5": playlists_menu, "6": history_menu, "7": stats_menu,
    }
    while True:
        header("MUSIC PLAYLIST & LISTENING HISTORY")
        print("  1) All songs        2) Add song      3) Delete song")
        print("  4) Search           5) Playlists     6) Listening history")
        print("  7) Stats & charts   0) Save & exit")
        choice = ask("  > ")
        if choice == "0":
            lib.save()
            print("  Saved. Bye!")
            return
        action = actions.get(choice)
        if action:
            action(lib)
            lib.save()
        else:
            print("  Unknown option.")


if __name__ == "__main__":
    main()
