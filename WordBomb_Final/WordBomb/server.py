"""Word Bomb server — SE239 Network Programming.

One TCP server, many clients. Every accepted connection gets its own thread
(handle_client). All shared data (players, waiting, matches) is changed only
while holding `lock`, so two client threads (or a turn timer) can never edit
the same match at the same moment.

Run:  python3 server.py          (default port 5050)
      python3 server.py 6000     (custom port)
Stop: Ctrl+C
"""
import socket
import sys
import threading
import time
from datetime import datetime
from game import Match, SECONDS, LIVES

HOST = '0.0.0.0'          # listen on every network interface (same Mac or LAN)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5050

# ---- shared state (only touch while holding `lock`) ----
players = {}              # username -> socket of every logged-in client
waiting = []              # usernames waiting for an opponent (FIFO queue)
matches = {}              # match number -> Match object
lock = threading.Lock()
next_match = 0


def log(text):
    """Print one line to the server console with time and thread name."""
    stamp = datetime.now().strftime('%H:%M:%S')
    print(f'[{stamp}] [{threading.current_thread().name}] {text}', flush=True)


# ---------------------------------------------------------------- sending
def reply(conn, message):
    """Send one protocol line on a raw socket (used before login)."""
    try:
        conn.sendall((message + '\n').encode('utf-8'))
    except OSError:
        pass


def send(name, message):
    """Send one protocol line to a logged-in player by username."""
    conn = players.get(name)
    if conn:
        reply(conn, message)


def broadcast(match, message):
    """Send the same line to both players of a match."""
    for name in match.players:
        send(name, message)


# ---------------------------------------------------------------- game flow
def find_match(name):
    for match in matches.values():
        if name in match.players:
            return match
    return None


def start_turn(match):
    """Pick a new prompt, tell both players whose turn it is, start the timer."""
    name = match.next_turn()
    match.deadline = time.monotonic() + SECONDS
    broadcast(match, f'TURN|{match.turn}|{name}|{match.prompt}|{SECONDS}')
    # The timer remembers the turn number; if the turn already changed when it
    # fires, timeout() ignores it.
    match.timer = threading.Timer(SECONDS, timeout, args=(match.number, match.turn))
    match.timer.daemon = True
    match.timer.start()


def finish(match, winner, reason):
    """End a match: stop its timer, announce the winner, remove it."""
    match.timer.cancel()
    broadcast(match, f'WIN|{winner}|{reason}')
    del matches[match.number]
    log(f'Match {match.number} finished: winner={winner} reason={reason}')


def expire(match):
    """The current player ran out of time: lose a life, pass the bomb."""
    name = match.players[match.index]
    match.lives[name] -= 1
    broadcast(match, f'BOOM|{name}|{match.lives[name]}')
    match.switch()
    if match.lives[name] == 0:
        finish(match, match.players[match.index], 'LIVES')
    else:
        start_turn(match)


def timeout(number, turn):
    """Runs in the timer thread when a turn's 10 seconds are over."""
    with lock:
        match = matches.get(number)
        if match and match.turn == turn:
            expire(match)


def pair_players():
    """Take waiting players two at a time and start a match for each pair."""
    global next_match
    while len(waiting) >= 2:
        first, second = waiting.pop(0), waiting.pop(0)
        next_match += 1
        match = Match(next_match, first, second)
        matches[next_match] = match
        log(f'Match {next_match} started: {first} vs {second}')
        broadcast(match, f'MATCH|{next_match}|{first}|{second}|{LIVES}')
        start_turn(match)


# ---------------------------------------------------------------- commands
# Each handler is called with the lock already held.
def valid_name(name):
    return 0 < len(name) <= 24 and all(c.isalnum() or c == '_' for c in name)


def handle_join(conn, name):
    """JOIN|name -> returns the username if accepted, otherwise None."""
    if not valid_name(name):
        reply(conn, 'ERROR|BAD_NAME')
        return None
    if name in players:
        reply(conn, 'ERROR|NAME_TAKEN')
        return None
    players[name] = conn
    waiting.append(name)
    send(name, 'WELCOME|' + name)
    send(name, 'WAITING')
    log(f'{name} logged in ({len(players)} online)')
    pair_players()
    return name


def handle_list(username):
    """LIST -> STATUS line with waiting players, every match and finished players."""
    fields = ['waiting=' + ','.join(waiting)]
    busy = set(waiting)
    for m in matches.values():
        fields.append(f'm{m.number}=' + ','.join(f'{n}:{m.lives[n]}' for n in m.players))
        busy.update(m.players)
    fields.append('finished=' + ','.join(n for n in players if n not in busy))
    send(username, 'STATUS|' + '|'.join(fields))


def handle_word(username, turn, word):
    """WORD|turn|word -> VALID to both players, or INVALID/ERROR to the sender."""
    m = find_match(username)
    if not m or turn != str(m.turn) or username != m.players[m.index]:
        send(username, 'ERROR|NOT_YOUR_TURN')
    elif time.monotonic() >= m.deadline:
        # The word arrived after the deadline but before the timer thread ran.
        m.timer.cancel()
        expire(m)
        send(username, 'ERROR|LATE_WORD')
    else:
        word = word.strip().lower()
        error = m.check(word)
        if error:
            send(username, 'INVALID|' + error)
        else:
            m.timer.cancel()
            m.used.add(word)
            broadcast(m, f'VALID|{username}|{word}')
            m.switch()
            start_turn(m)


def handle_ready(username):
    """READY -> a finished player goes back into the waiting queue."""
    if username in waiting or find_match(username):
        send(username, 'ERROR|ALREADY_PLAYING')
        return
    waiting.append(username)
    send(username, 'WAITING')
    pair_players()


def remove_player(username):
    """Called when a client quits or its connection breaks."""
    if username in waiting:
        waiting.remove(username)
    if username in players:
        del players[username]
        m = find_match(username)
        if m:
            winner = next(n for n in m.players if n != username)
            finish(m, winner, 'FORFEIT')


# ---------------------------------------------------------------- per-client thread
def handle_client(conn, addr):
    """One thread per client: read lines, run the matching command."""
    username = None
    log(f'Connected: {addr[0]}:{addr[1]}')
    try:
        with conn.makefile('r', encoding='utf-8', errors='replace') as reader:
            for line in reader:                      # one message = one line
                line = line.strip()
                log(f'{username or addr[1]} -> {line}')
                parts = line.split('|')
                command = parts[0]
                with lock:
                    if command == 'QUIT' and len(parts) == 1:
                        break
                    elif command == 'JOIN' and len(parts) == 2 and username is None:
                        username = handle_join(conn, parts[1].strip())
                    elif command in ('LIST', 'WORD', 'READY') and username is None:
                        reply(conn, 'ERROR|NOT_LOGGED_IN')
                    elif command == 'LIST' and len(parts) == 1:
                        handle_list(username)
                    elif command == 'WORD' and len(parts) == 3:
                        handle_word(username, parts[1], parts[2])
                    elif command == 'READY' and len(parts) == 1:
                        handle_ready(username)
                    else:
                        reply(conn, 'ERROR|BAD_MESSAGE')
    except OSError:
        pass                                         # sudden disconnect
    finally:
        with lock:
            remove_player(username)
        conn.close()
        log(f'Disconnected: {username or addr}')


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        server.settimeout(1.0)   # wake up every second so Ctrl+C also works on Windows
        log(f'Word Bomb server running on port {PORT} (Ctrl+C to stop)')
        try:
            while True:
                try:
                    conn, addr = server.accept()
                except socket.timeout:
                    continue
                conn.settimeout(None)
                threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        except KeyboardInterrupt:
            with lock:
                for name in list(players):
                    send(name, 'SHUTDOWN')
            log('Server stopped')


if __name__ == '__main__':
    main()
