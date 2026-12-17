# Music Playlist & Listening History (DSA Project)

A music player website backed by Python. It manages songs, playlists and listening history.
The browser shows the page, and the Python server does all the work using the data structures below.
A terminal version is included too.
Every data structure is written from scratch in [data_structures/](data_structures/).
Nothing comes from `heapq`, `collections` or other libraries.

## Key feature: your favourite plays first

Each playlist counts how many times **you** played each song in it.
When a song reaches **3 plays** (`FAVOURITE_THRESHOLD` in [models.py](models.py)), it counts as a favourite.
The next time you open the playlist, favourites move to the front and the top one plays first.

How it works:
1. Each play updates `play_counts` (a **HashMap**: song id → count) in O(1).
2. When the playlist opens, every played song goes into a **Max-Heap** keyed on `(play count, last played)`.
   Building the heap is O(n), and popping k favourites is O(k log n).
3. Songs at or above the threshold come first, most played first. If two songs have the same count, the more recent one wins.
   The other songs keep your own order.
4. That order is loaded into a **Doubly Linked List**, so Next and Back are O(1).

Counts are kept per playlist, so a song can be your favourite in "Workout" without changing "Chill Vibes".

## Features

- Add, delete, list and sort songs (by title, artist, duration or most played)
- Search by the start of any word in a title or artist (e.g. `lig` finds "Lost in Lights")
- Create, rename and delete playlists; add, remove and reorder songs
- Player: next, back, Up Next queue, shuffle, repeat
- Listening history, newest first, with date and time
- Stats: total listening time, top songs, top artists, favourite genres
- Saves to `data/library.json` after every change. On the first run it loads sample songs.

## Data structures used

| Data structure | File | Used for | Main operations |
|---|---|---|---|
| Doubly Linked List | `linked_list.py` | Playlist order, play order | append O(1), next/prev O(1), remove O(n), move O(n) |
| Hash Map (chaining) | `hash_map.py` | Songs by id, playlists by name, play counts | get/put/remove O(1) average |
| Max-Heap | `max_heap.py` | Favourites, top songs, top artists | heapify O(n), push/pop O(log n) |
| Stack | `stack.py` | Listening history (last played on top) | push/pop/peek O(1) |
| Queue (linked) | `queue.py` | Up Next queue | enqueue/dequeue O(1) |
| Trie | `trie.py` | Prefix search on titles and artists | insert O(L), search O(P + M) |
| Merge Sort | `sorting.py` | Sorting the library | O(n log n), stable |
| Fisher–Yates | `sorting.py` | Shuffle | O(n) |

## Project structure

```
server.py          web server + JSON API (Python standard library only)
web/index.html     the website (HTML, CSS, JavaScript)
main.py            terminal version (menus)
library.py         MusicLibrary: links all structures together, save/load JSON
models.py          Song, Playlist (favourite logic)
player.py          PlaySession: next/back/queue/shuffle/repeat
data_structures/   hand-written DS + algorithms
tests/             unit tests
```

How the website works: the page sends requests such as `POST /api/player/next` to `server.py`.
The server runs the Python data structures and sends back the new state as JSON, and the page redraws.
The website itself contains no DSA logic.

## How to run

Requires Python 3.8+ and no extra packages.

**Website:**

```
python server.py
```

This opens http://127.0.0.1:8000 in your browser. Press Ctrl+C in the terminal to stop it.

**Put it online (Render, free):**

GitHub Pages, Netlify and Vercel can't run this project, because they only serve files and cannot run `server.py`.
Use Render instead:

1. Sign in at https://render.com with GitHub.
2. Click **New → Blueprint** and pick this repository. Render reads `render.yaml`.
3. Click **Apply**. After a minute or two, you get a link like `https://music-playlist-xxxx.onrender.com`.

On the free plan, the site sleeps after 15 minutes without visitors, so the first visit after that takes about 30 to 60 seconds.
Data is reset to the sample songs whenever Render restarts or redeploys the site.
Everyone who opens the link shares the same library.

**Terminal version:**

```
python main.py
```

Playback is simulated with a progress bar. Use the **1× / 10× / 30×** button in the player to speed it up for a demo.
Each song that starts counts as one listen.

Run the tests:

```
python -m unittest discover -s tests -v
```

To start over with the sample data, delete the `data` folder.

