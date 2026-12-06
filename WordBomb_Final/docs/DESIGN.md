# Word Bomb — Design

SE239 Network Programming · Topic: Two-Player Game Server (Section 2.2 of the project guide)

## 1. Requirements

### Functional requirements
| ID | Requirement |
|----|-------------|
| FR1 | A client logs in with a unique username (1–24 letters, digits or `_`) before it can play. |
| FR2 | The server pairs waiting players two at a time into a match; several matches can run at once. |
| FR3 | Players take turns. On each turn the server sends a 2-letter prompt; the active player must type a real English word containing it within 10 seconds. |
| FR4 | The server checks every word (contains the prompt, is in the dictionary, not used before in this match) and tells both players the result. |
| FR5 | If the time runs out, the player loses one of 3 lives; at 0 lives the opponent wins. |
| FR6 | `LIST` shows the current state: waiting players, every running match with lives, and finished players. |
| FR7 | `QUIT` (or closing the window) disconnects cleanly; the opponent wins by forfeit. |
| FR8 | After a match ends, a player can press PLAY AGAIN (`READY`) to be paired again. |
| FR9 | Each client has a Tkinter GUI showing players, lives, prompt, countdown, used words and feedback. |

### Non-functional requirements
| ID | Requirement |
|----|-------------|
| NFR1 | One server must support at least 3 (tested with 5) clients connected at the same time over TCP. |
| NFR2 | The server must not crash on malformed input or sudden disconnects; other clients keep playing. |
| NFR3 | The GUI must stay responsive while waiting for network messages (networking runs in a background thread). |
| NFR4 | Only the Python standard library is used (socket, threading, queue, tkinter). |
| NFR5 | The server is the single source of truth: clients never decide if a word is valid or who wins. |

## 2. Architecture

![Architecture diagram](architecture.png)

- **server.py** — listens on `0.0.0.0:5050`. The main thread only runs the `accept()` loop. Each accepted connection gets its own thread running `handle_client()`.
- **game.py** — the `Match` class: players, lives, turn number, prompt, used words and the `check()` rule. It has no networking code.
- **client.py** — Tkinter GUI. A background thread reads lines from the socket and puts them in a `queue.Queue`; the Tk main loop empties the queue every 50 ms (`poll()`) and updates the screen.
- **Turn timers** — each turn starts a `threading.Timer(10 s)`. When it fires it locks the shared state and takes a life if that turn is still active.

(`architecture.dot` is the Graphviz source of the picture: `dot -Tpng architecture.dot -o architecture.png`.)

## 3. Message format

- Transport: TCP, port 5050, UTF-8 text.
- **One message = one line** ending in `\n` (TCP is a byte stream, so the newline marks where each message ends).
- Fields are separated by `|`. The first field is the message type.

### Client → Server
| Message | When | Meaning / server reaction |
|---------|------|---------------------------|
| `JOIN|<name>` | Once, right after connecting | Log in. Server replies `WELCOME` + `WAITING`, or `ERROR|NAME_TAKEN` / `ERROR|BAD_NAME`. |
| `WORD|<turn>|<word>` | During your turn | Submit a word for turn number `<turn>`. Server replies `VALID` (to both), `INVALID|reason`, or `ERROR`. |
| `LIST` | Any time after login | Ask for the status. Server replies `STATUS|...`. |
| `READY` | After a match ended | Join the waiting queue again (play again). |
| `QUIT` | Any time | Clean disconnect. Server closes the connection; opponent wins by forfeit. |

### Server → Client
| Message | Sent to | Meaning |
|---------|---------|---------|
| `WELCOME|<name>` | The new player | Login accepted. |
| `WAITING` | One player | You are in the queue waiting for an opponent. |
| `MATCH|<id>|<p1>|<p2>|<lives>` | Both players | A match started between p1 and p2, each with `<lives>` lives. |
| `TURN|<turn>|<name>|<prompt>|<seconds>` | Both players | It is `<name>`'s turn; word must contain `<prompt>`; `<seconds>` to answer. |
| `VALID|<name>|<word>` | Both players | `<name>`'s word was accepted; turn passes. |
| `INVALID|<reason>` | Sender only | Word rejected; still your turn. Reasons: `NO_PROMPT`, `NOT_A_WORD`, `USED`. |
| `BOOM|<name>|<lives>` | Both players | `<name>` ran out of time and now has `<lives>` lives. |
| `WIN|<name>|<reason>` | Both players | Match over. Reasons: `LIVES` (opponent lost all lives), `FORFEIT` (opponent left). |
| `STATUS|waiting=a,b|m1=x:3,y:2|finished=c` | Sender only | Reply to `LIST`: waiting players, each match `m<id>` with lives, finished players. |
| `SHUTDOWN` | Every player | The server is being stopped (Ctrl+C). |
| `ERROR|<reason>` | Sender only | Request rejected. Reasons below. |

### Error reasons
| Reason | Cause |
|--------|-------|
| `BAD_MESSAGE` | Unknown command or wrong number of fields (e.g. `HELLO`, `WORD|x`). |
| `BAD_NAME` | Username empty, longer than 24, or has characters other than letters/digits/`_`. |
| `NAME_TAKEN` | Another online client already uses that name. |
| `NOT_LOGGED_IN` | `LIST`, `WORD` or `READY` sent before a successful `JOIN`. |
| `NOT_YOUR_TURN` | Word sent by the wrong player, for an old turn number, or while not in a match. |
| `LATE_WORD` | Word arrived after the 10-second deadline (the player also loses a life). |
| `ALREADY_PLAYING` | `READY` sent while already waiting or in a match. |

### Example exchange
```
C(Alice) -> JOIN|Alice            S -> WELCOME|Alice, WAITING
C(Bob)   -> JOIN|Bob              S -> WELCOME|Bob, WAITING
                                  S -> (both) MATCH|1|Alice|Bob|3
                                  S -> (both) TURN|1|Alice|AR|10
C(Alice) -> WORD|1|car            S -> (both) VALID|Alice|car
                                  S -> (both) TURN|2|Bob|ST|10
          ... 10 s pass ...       S -> (both) BOOM|Bob|2, TURN|3|Alice|IN|10
C(Bob)   -> QUIT                  S -> (Alice) WIN|Alice|FORFEIT
```

## 4. Handling multiple clients

The server uses **one thread per connected client**. The main thread loops on `accept()`; for every new socket it starts `threading.Thread(target=handle_client)`, so a slow or idle client never blocks the others.

All threads share three structures: `players` (name → socket), `waiting` (queue of names) and `matches` (id → `Match`). They are protected by **one `threading.Lock`**: every command is handled inside `with lock:`, and the turn timer also takes the lock before changing a match. This means two events for the same match (for example a word arriving at the same moment the timer fires) are processed one after the other, never at the same time.

The timer race is handled with the **turn number**: every timer remembers which turn it was created for. If a valid word already moved the game to the next turn, `timeout()` sees that `match.turn` changed and does nothing. A word that arrives after the deadline but before the timer thread runs is caught by comparing with `match.deadline` (`time.monotonic()`).

A sudden disconnect makes the socket read end (or raise `OSError`). The `finally:` block in `handle_client` always runs: it removes the player, ends their match with `WIN|<opponent>|FORFEIT`, and closes the socket. Other threads are not affected, so the server keeps running.

On the client, the socket is read in a background thread and messages are passed to the Tkinter main thread through a `queue.Queue`, because Tkinter widgets must only be changed from the main thread.
