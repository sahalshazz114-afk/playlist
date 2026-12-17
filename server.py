"""Web version: a small JSON API over the same Python data structures,
plus the website in web/index.html.

Run:   python server.py            (opens http://127.0.0.1:8000 in your browser)
       python server.py --port 9000 --no-browser

Uses only the Python standard library - nothing to install.
"""
import json
import os
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from library import SORT_KEYS, MusicLibrary
from models import FAVOURITE_THRESHOLD
from player import PlaySession

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "data", "library.json")
WEB_DIR = os.path.join(ROOT, "web")

lib = MusicLibrary.load(DATA_FILE)
session = None            # the current PlaySession (one listener: you)
lock = threading.Lock()   # one request changes the library at a time


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


# ======================= JSON shapes =======================
def song_json(s):
    d = s.to_dict()
    d["duration_str"] = s.duration_str
    return d


def playlist_json(pl):
    return {
        "name": pl.name,
        "songs": pl.songs.to_list(),                 # your order (linked list)
        "order": pl.smart_order(),                   # play order: favourites first
        "favourites": pl.favourites(),
        "ranking": [[sid, c] for sid, c in pl.ranking()],  # max-heap output
        "counts": {str(sid): pl.count(sid) for sid in pl.songs},
    }


def player_json():
    if session is None:
        return None
    pos, total = session.position()
    return {
        "playlist": session.playlist.name,
        "current": session.current_id,
        "from_queue": session.from_queue is not None,
        "position": pos,
        "total": total,
        "queue": list(session.up_next),
        "upcoming": session.upcoming(10),
        "shuffle": session.shuffle,
        "repeat": session.repeat,
        "play_seq": lib.play_seq,
    }


def stats_json():
    return {
        "total_plays": sum(s.play_count for s in lib.songs.values()),
        "listen_seconds": lib.total_listen_seconds,
        "songs": len(lib.songs),
        "playlists": len(lib.playlists),
        "top_songs": [song_json(s) for s in lib.top_songs(5)],
        "top_artists": [[a, c] for a, c in lib.top_artists(5)],
        "top_genres": [[g, c] for g, c in lib.top_genres(5)],
    }


def state():
    return {
        "threshold": FAVOURITE_THRESHOLD,
        "songs": [song_json(s) for s in lib.all_songs("title")],
        "playlists": [playlist_json(p) for p in lib.playlist_list()],
        "history": [{"song": song_json(s), "playlist": e.get("playlist"), "time": e.get("time")}
                    for s, e in lib.recent_history(50)],
        "history_total": len(lib.history),
        "stats": stats_json(),
        "player": player_json(),
    }


def saved():
    lib.save()
    return state()


# ======================= helpers =======================
def to_int(value, name="id"):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ApiError(f"Invalid {name}")


def parse_duration(raw):
    raw = str(raw or "").strip()
    if not raw:
        return 180
    try:
        if ":" in raw:
            m, s = raw.split(":")
            seconds = int(m) * 60 + int(s)
        else:
            seconds = int(raw)
    except ValueError:
        raise ApiError("Duration must look like 3:25 or a number of seconds")
    if seconds <= 0 or seconds > 3 * 3600:
        raise ApiError("Duration must be between 0:01 and 3:00:00")
    return seconds


def need_playlist(name):
    pl = lib.get_playlist(name)
    if pl is None:
        raise ApiError("Playlist not found", 404)
    return pl


def need_song(song_id):
    song = lib.get_song(to_int(song_id, "song id"))
    if song is None:
        raise ApiError("Song not found", 404)
    return song


def need_session():
    if session is None:
        raise ApiError("Nothing is playing. Open a playlist and press Play.")
    return session


# ======================= routes =======================
def route(method, p, query, body):
    global session

    if p == ["state"] and method == "GET":
        return state()

    # ---- songs ----
    if p == ["songs"] and method == "GET":
        sort = query.get("sort", ["title"])[0]
        if sort not in SORT_KEYS:
            raise ApiError("Unknown sort")
        desc = query.get("desc", ["0"])[0] == "1"
        return {"songs": [song_json(s) for s in lib.all_songs(sort, desc)]}   # merge sort

    if p == ["songs"] and method == "POST":
        title = str(body.get("title", "")).strip()
        artist = str(body.get("artist", "")).strip()
        if not title or not artist:
            raise ApiError("Title and artist are required")
        lib.add_song(title, artist, str(body.get("genre", "")), parse_duration(body.get("duration")))
        return saved()

    if len(p) == 2 and p[0] == "songs" and method == "DELETE":
        song = need_song(p[1])
        in_session = session is not None and (song.id in session.order or song.id in list(session.up_next))
        lib.delete_song(song.id)
        if in_session:
            session = None
        return saved()

    if p == ["search"] and method == "GET":
        q = query.get("q", [""])[0]
        return {"songs": [song_json(s) for s in lib.search(q)] if q.strip() else []}   # trie

    # ---- playlists ----
    if p == ["playlists"] and method == "POST":
        if lib.create_playlist(str(body.get("name", ""))) is None:
            raise ApiError("Playlist name is empty or already used")
        return saved()

    if len(p) >= 2 and p[0] == "playlists":
        pl = need_playlist(p[1])
        if len(p) == 2 and method == "PATCH":
            if not lib.rename_playlist(pl.name, str(body.get("name", ""))):
                raise ApiError("New name is empty or already used")
            return saved()
        if len(p) == 2 and method == "DELETE":
            lib.delete_playlist(pl.name)
            if session is not None and session.playlist is pl:
                session = None
            return saved()
        if len(p) == 3 and p[2] == "songs" and method == "POST":
            song = need_song(body.get("song_id"))
            if not pl.add_song(song.id):
                raise ApiError("That song is already in this playlist")
            return saved()
        if len(p) == 4 and p[2] == "songs" and method == "DELETE":
            if not pl.remove_song(to_int(p[3], "song id")):
                raise ApiError("Song is not in this playlist", 404)
            return saved()
        if len(p) == 3 and p[2] == "move" and method == "POST":
            a, b = to_int(body.get("from"), "position"), to_int(body.get("to"), "position")
            if not (1 <= a <= len(pl) and 1 <= b <= len(pl)):
                raise ApiError("Position out of range")
            pl.move_song(a, b)
            return saved()

    # ---- player ----
    if len(p) == 2 and p[0] == "player" and method == "POST":
        action = p[1]
        if action == "open":
            pl = need_playlist(str(body.get("playlist", "")))
            if len(pl) == 0:
                raise ApiError("This playlist is empty. Add some songs first.")
            start_id = body.get("song_id")
            session = PlaySession(lib, pl)
            session.start(to_int(start_id, "song id") if start_id is not None else None)
            return saved()
        s = need_session()
        if action == "next":
            song = s.next()
            result = saved()
            if song is None:
                result["ended"] = True
            return result
        if action == "back":
            if s.back() is None:
                raise ApiError("This is the first song")
            return saved()
        if action == "queue":
            song = need_song(body.get("song_id"))
            s.enqueue(song.id)
            return saved()
        if action == "shuffle":
            s.toggle_shuffle()
            return saved()
        if action == "repeat":
            s.toggle_repeat()
            return saved()
        if action == "stop":
            session = None
            return saved()

    # ---- history ----
    if p == ["history"] and method == "DELETE":
        lib.clear_history()
        return saved()

    raise ApiError("Not found", 404)


# ======================= HTTP =======================
CONTENT_TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript",
                 ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # keep the terminal quiet

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PATCH(self):
        self._handle("PATCH")

    def do_DELETE(self):
        self._handle("DELETE")

    def _send(self, status, payload, content_type="application/json"):
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError("Invalid JSON body")
        if not isinstance(data, dict):
            raise ApiError("Invalid JSON body")
        return data

    def _static(self, path):
        rel = "index.html" if path in ("", "/") else unquote(path).lstrip("/")
        full = os.path.realpath(os.path.join(WEB_DIR, rel))
        if not full.startswith(os.path.realpath(WEB_DIR) + os.sep) or not os.path.isfile(full):
            return self._send(404, b"Not found", "text/plain")
        with open(full, "rb") as f:
            data = f.read()
        ctype = CONTENT_TYPES.get(os.path.splitext(full)[1].lower(), "application/octet-stream")
        self._send(200, data, ctype)

    def _handle(self, method):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            if method == "GET":
                return self._static(url.path)
            return self._send(404, {"error": "Not found"})
        try:
            body = self._body() if method in ("POST", "PATCH") else {}
            parts = [unquote(part) for part in url.path[len("/api/"):].strip("/").split("/")]
            with lock:
                result = route(method, parts, parse_qs(url.query), body)
            self._send(200, result)
        except ApiError as e:
            self._send(e.status, {"error": str(e)})
        except Exception as e:  # unexpected bug: show it in the terminal, keep the server running
            traceback.print_exc()
            self._send(500, {"error": f"Server error: {e}"})


def main():
    args = sys.argv[1:]
    hosted = "PORT" in os.environ  # Render (and similar hosts) tell us the port to use
    if hosted:
        server = ThreadingHTTPServer(("0.0.0.0", int(os.environ["PORT"])), Handler)
        print(f"Music Playlist is running on port {os.environ['PORT']}", flush=True)
    else:
        port = int(args[args.index("--port") + 1]) if "--port" in args else 8000
        server = None
        for candidate in range(port, port + 10):
            try:
                server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
                port = candidate
                break
            except OSError:
                continue
        if server is None:
            sys.exit(f"Ports {port}-{port + 9} are all busy. Try: python server.py --port 9000")
        url = f"http://127.0.0.1:{port}"
        print(f"Music Playlist is running at {url}  (press Ctrl+C to stop)")
    if not hosted and "--no-browser" not in args:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Your data is saved in data/library.json")
    finally:
        lib.save()


if __name__ == "__main__":
    main()
