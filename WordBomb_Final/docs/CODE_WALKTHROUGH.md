# Code walkthrough — prepare for the presentation and Q&A

The rubric gives **zero for Presentation & Q&A (5 pts)** to a member who can't explain the main program, and **zero for Implementation (8 pts)** to a member who can't explain their own code. Every member should be able to answer every question in section 3, not only the questions about their own part.

## 1. What happens, step by step

1. `python3 server.py` → `main()` creates a TCP socket, `bind(('0.0.0.0', 5050))`, `listen()`, then loops on `accept()`.
2. `python3 client.py` → the welcome screen. Pressing LET'S PLAY! runs `Client.connect()`: `socket.create_connection((ip, 5050))`, sends `JOIN|name`, starts the `receive_messages` thread, shows the game screen.
3. Server: `accept()` returns a new socket → a new thread runs `handle_client(conn, addr)`. It reads the socket line by line (`conn.makefile('r')`). Each line is split on `|` and dispatched inside `with lock:`.
4. `handle_join` checks the name, stores `players[name] = conn`, appends to `waiting`, sends `WELCOME` and `WAITING`, then calls `pair_players()`.
5. `pair_players` pops two names, creates `Match(...)` (game.py), sends `MATCH` to both, calls `start_turn`.
6. `start_turn` → `match.next_turn()` picks a prompt and increases `match.turn`; sends `TURN|turn|name|prompt|10` to both; starts a `threading.Timer(10, timeout, (match_number, turn))`.
7. Player types a word → client sends `WORD|turn|word` → `handle_word` checks turn/player/deadline, then `match.check(word)`. Valid → cancel timer, `VALID` to both, `switch()`, `start_turn()`. Invalid → `INVALID|reason` only to the sender.
8. Timer fires → `timeout()` takes the lock; if `match.turn` is still the same turn → `expire()`: life −1, `BOOM` to both, switch player, either `finish(..., 'LIVES')` or next turn.
9. `QUIT` or a broken connection → the `for line in reader` loop ends → `finally:` → `remove_player()` → opponent gets `WIN|name|FORFEIT` → socket closed. Other threads keep running.
10. Ctrl+C on the server → `KeyboardInterrupt` in `main()` → `SHUTDOWN` sent to every player → server exits.

## 2. Who explains what (suggested split — adjust to who actually wrote what, and match your Git commits)

| Part | Files / functions | Suggested owner |
|------|-------------------|-----------------|
| Server networking & multi-client | `server.py`: `main`, `handle_client`, `lock`, `remove_player`, `reply/send/broadcast`, shutdown | Server lead |
| Game logic & matchmaking | `game.py` (`Match`, `check`, `next_turn`, `switch`), `server.py`: `pair_players`, `start_turn`, `timeout`, `expire`, `finish`, `handle_word`, `handle_ready` | Game / messages lead |
| Message format & status | `docs/DESIGN.md` tables, `handle_join`, `handle_list`, error reasons | Messages / data lead |
| GUI client | `client.py`: `connect`, `receive_messages`, `poll`, `handle`, `show_status`, `play_again`, `close` | Client lead |
| Testing, Wireshark, video | `test_wordbomb.py`, `test_network.py`, test table, capture | Testing & demo lead |

## 3. Questions you should be able to answer

**Why TCP and not UDP?** TCP is reliable and ordered: a `WORD` or `WIN` must never be lost or arrive out of order. A turn-based game sends few messages, so TCP's overhead does not matter.

**How do you know where one message ends?** TCP is a byte stream with no message boundaries — two `send`s may arrive in one `recv`, or one may be split. Every message ends with `\n`, and both sides read with `makefile().readline()` / `for line in reader`, which returns exactly one complete line.

**How does the server handle several clients at once?** One thread per client (`threading.Thread(target=handle_client)` after each `accept()`). The main thread only accepts.

**Why do you need the lock? What would go wrong without it?** Several threads (and timers) change `players`, `waiting` and `matches`. Example without a lock: Alice sends a valid word at the same instant her timer fires — both could change the turn, and she could lose a life even though she answered. With `with lock:` only one runs at a time.

**How do you stop an old timer from taking a life after a valid word?** Two protections: `m.timer.cancel()`, and the timer carries the turn number — `timeout()` only acts `if match.turn == turn`.

**What happens if a client's Wi-Fi drops / the window is killed?** `readline` returns empty or raises `OSError`; the loop ends; `finally:` always runs `remove_player()`, the opponent gets `WIN|...|FORFEIT`, the socket is closed. The server and the other matches continue.

**What happens if someone sends garbage, e.g. `HELLO` or `WORD|x`?** No `elif` matches the command/field count → `ERROR|BAD_MESSAGE`. Nothing crashes.

**Who decides if a word is valid — client or server? Why?** Only the server (`Match.check`). A client could be modified to cheat, so the server is the single source of truth.

**Why does the client use a queue?** Tkinter is not thread-safe; only the main thread may change widgets. The receive thread puts lines into `queue.Queue`; `poll()` runs every 50 ms in the main thread via `root.after` and handles them. That keeps the GUI responsive.

**How does the client countdown stay in sync?** The server sends `<seconds>` in `TURN`; the client sets its own `deadline = time.monotonic() + seconds` and redraws the bar each poll. The server's timer is the one that actually counts.

**What does LIST return?** `STATUS|waiting=...|m1=Alice:3,Bob:2|finished=...` — built in `handle_list` from the shared state.

**Why `0.0.0.0` on the server but `127.0.0.1` in the client?** `0.0.0.0` means listen on every interface (localhost and Wi-Fi). The client must connect to a real address: `127.0.0.1` for the same computer, the server's LAN IP for another laptop.

**What is `SO_REUSEADDR` for?** So the server can restart immediately on port 5050 without "Address already in use" while old connections are in TIME_WAIT.

**Why `server.settimeout(1.0)` on the listening socket?** `accept()` wakes up every second, so Ctrl+C is noticed on Windows too.

**Why `time.monotonic()` and not `time.time()`?** Monotonic time never jumps if the computer's clock is changed.

**How does the explosion effect work without freezing the game?** `explode()` in client.py draws a frame (spiky fireball, shockwave rings, sparks, comic word) and schedules the next frame with `root.after(30, ...)` — about 15–18 frames. It never uses `time.sleep`, so the Tk main loop keeps handling network messages between frames. Every effect shape has the tag `'fx'` so `canvas.delete('fx')` removes them all at the end; screen shake moves every item with `canvas.move('all', dx, dy)` and moves it back. It runs on `INVALID` (wrong word, small) and `BOOM` (time out, big). It is client-side only — the protocol did not change.

**How does the burning fuse timer work?** The old progress bar is now a rope (`self.rope`, `self.rope_twist`) with a charred dashed trail behind it. Every 50 ms `poll()` calls `set_bar(remaining)`: the rope is redrawn from the left end to `tip = x0 + width * remaining / 10`, a flickering spark (`spark_burst`) is drawn at the tip (bigger and orange in the last 3 seconds), and small ember ovals are added behind it. `move_embers()` moves each ember with a little gravity and deletes it after a few frames. When the server's `BOOM` arrives (time ran out), `explode('BOOM!', big=True)` blows up the bomb. The countdown on screen is only a display; the server's `threading.Timer` decides when time is really up.

**Known limitations (good to admit):** the CMU dictionary also contains some names and rare words; no passwords; text protocol is unencrypted (visible in Wireshark); a player who loses can only rematch, not choose an opponent.
