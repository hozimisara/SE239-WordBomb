# 💣 Word Bomb — SE239 Network Programming

A multiplayer word duel built with Python **TCP sockets**, **threading** and a **Tkinter** GUI.
One server pairs connected clients into two-player matches. On each turn the server sends a two-letter prompt (e.g. `AR`); the active player has 10 seconds to type a real English word that contains it (e.g. `CAR`). Run out of time and the bomb explodes — you lose one of your 3 lives.

**Course:** SE239 Network Programming — Dr. Ahmad Sawalmeh — Alfaisal University, Fall 2026–2027
**Topic:** Two-Player Game Server (guide section 2.2)

| Member | Student ID |
|--------|-----------|
| Sarah Almoqhim | 202502039 |
| Alanoud Alnasser | 202501269 |
| Sarah Alhezaimi | 202501568 |
| Deema Aldawood | 202501812 |

## Requirements
- Python 3.8+ with Tkinter (check with `python3 -m tkinter` — a small window should open).
- No extra packages.

## How to run

### 1. Start the server
```sh
cd WordBomb
python3 server.py            # Windows: python server.py
```
The server listens on **TCP port 5050** on all network interfaces and prints every connection and message it receives. Stop it with **Ctrl+C** — connected clients are told `SHUTDOWN`.
Optional: `python3 server.py 6000` runs on another port (the GUI uses 5050).

### 2. Start three or more clients
Open a new terminal for each client:
```sh
cd WordBomb
python3 client.py
```
In each window type a **different username**, keep server IP `127.0.0.1` (same computer) and press **LET'S PLAY!**
- Clients 1 and 2 are paired into match 1, clients 3 and 4 into match 2, and so on. An odd player waits for the next one.
- **Different laptops on the same Wi-Fi:** type the server laptop's IP address (macOS: `ipconfig getifaddr en0`; Windows: `ipconfig`) in the *Server IP* box. The network must allow device-to-device traffic on TCP 5050.

### 3. Playing
| Button / action | What it does | Protocol message |
|-----------------|--------------|------------------|
| LET'S PLAY! | Connect and log in | `JOIN|name` |
| PASS THE BOMB! / Enter | Submit your word (only on your turn) | `WORD|turn|word` |
| PLAYER STATUS | Show waiting players, running matches with lives, finished players | `LIST` |
| PLAY AGAIN | After a match ends, go back in the queue | `READY` |
| DISCONNECT / close window | Leave cleanly — your opponent wins by forfeit | `QUIT` |

## Project structure
```
README.md                 this file
WordBomb/
  server.py               TCP server: accept loop, one thread per client, matchmaking, turns, timers
  game.py                 Match class and word rules (no networking)
  client.py               Tkinter GUI client + background receive thread
  words.txt               dictionary (CMU Pronouncing Dictionary words)
  test_wordbomb.py        unit tests for game rules
  test_network.py         integration test: fake TCP clients against a real server
  sounds/  screenshots/
docs/
  DESIGN.md               requirements, architecture diagram, message format, multi-client handling
  architecture.png/.dot   architecture diagram
  CODE_WALKTHROUGH.md     how the code works (presentation / Q&A preparation)
  FINAL_CHECKLIST.md      submission, video and report checklist
  REPORT_OUTLINE.md       report section outline
  MILESTONES_WEEK6_8.md   earlier milestone notes
```

## Protocol (summary)
UTF-8 text over TCP, **one message per line** (`\n`), fields separated by `|`.
- Client → Server: `JOIN|name`, `WORD|turn|word`, `LIST`, `READY`, `QUIT`
- Server → Client: `WELCOME`, `WAITING`, `MATCH`, `TURN`, `VALID`, `INVALID`, `BOOM`, `WIN`, `STATUS`, `SHUTDOWN`, `ERROR`

Full table with every field, error reason and an example exchange: [docs/DESIGN.md](docs/DESIGN.md#3-message-format).

## Multi-client handling (summary)
One thread per client; shared `players`, `waiting` and `matches` protected by a single `threading.Lock`; each turn has a `threading.Timer` that is ignored if the turn already moved on. Details: [docs/DESIGN.md](docs/DESIGN.md#4-handling-multiple-clients).

## Tests
Run from the `WordBomb` folder:
```sh
python3 -m unittest -v test_wordbomb     # game rules
python3 test_network.py                  # ~15 s, starts its own server on port 5051
```
`test_network.py` connects 5 clients over real TCP and checks: commands before login, bad username, duplicate username, two matches at once, `LIST`, malformed messages, wrong-turn words, invalid and valid words, turn switching, a real 10-second timeout, clean `QUIT`, sudden disconnect, the server staying up afterwards, and `READY` rematch.

## Credits and acknowledgements
- Python standard library: `socket`, `threading`, `queue`, `tkinter`, `subprocess`.
- Dictionary: CMU Pronouncing Dictionary, filtered to alphabetic entries — license in `WordBomb/DICTIONARY_LICENSE.txt`.
- GUI artwork is drawn with Tkinter Canvas shapes; sound effects in `WordBomb/sounds/`.
- AI tools: ChatGPT helped with the first implementation and debugging; Claude (Anthropic) helped review the code, refactor the server command handlers, add the PLAY AGAIN / shutdown / status-window features, extend the tests and draft the design documentation. All code was reviewed and tested by the team.

### Arcade audio (macOS)
The approved 10-second countdown WAV starts on each server TURN message and stops on VALID, BOOM, WIN, waiting, disconnect or window close. BOOM plays the separate approved explosion WAV; invalid words use the error effect without restarting the timer. Audio uses macOS afplay; other platforms retain the basic bell fallback.
