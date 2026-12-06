"""Network integration test for Word Bomb.

Starts its own server on port 5051 (so it does not clash with a server you
are running on 5050), connects fake clients over real TCP sockets and checks
the replies. Run from the WordBomb folder:  python3 test_network.py
Takes about 15 seconds because one test waits for a real 10-second timeout.
"""
import socket
import subprocess
import sys
import time
from game import WORDS, SECONDS

PORT = 5051


class FakeClient:
    def __init__(self):
        self.sock = socket.create_connection(('127.0.0.1', PORT), timeout=SECONDS + 5)
        self.reader = self.sock.makefile('r', encoding='utf-8')

    def send(self, message):
        self.sock.sendall((message + '\n').encode('utf-8'))

    def expect(self, prefix):
        """Read lines until one starts with prefix (skips unrelated lines)."""
        while True:
            line = self.reader.readline().strip()
            if not line:
                raise AssertionError(f'Connection closed while waiting for {prefix}')
            if line.startswith(prefix):
                return line

    def close(self):
        self.sock.close()


def word_for(prompt, used=()):
    return next(w for w in sorted(WORDS) if prompt.lower() in w and w not in used)


def run():
    server = subprocess.Popen([sys.executable, 'server.py', str(PORT)], stdout=subprocess.DEVNULL)
    clients = []

    def connect():
        c = FakeClient()
        clients.append(c)
        return c

    try:
        time.sleep(1.5)

        # 1. Commands before login are rejected
        x = connect()
        x.send('LIST'); x.expect('ERROR|NOT_LOGGED_IN')
        x.send('JOIN|bad name!'); x.expect('ERROR|BAD_NAME')
        print('PASS: LIST before login and bad username rejected')

        # 2. Four clients at once -> two matches
        a, b, c, d = [connect() for _ in range(4)]
        for client, name in zip((a, b, c, d), ('Alice', 'Bob', 'Carol', 'Dan')):
            client.send('JOIN|' + name); client.expect('WELCOME|' + name)
        x.send('JOIN|Alice'); x.expect('ERROR|NAME_TAKEN')
        turn = a.expect('TURN|').split('|'); b.expect('TURN|'); c.expect('TURN|'); d.expect('TURN|')
        a.send('LIST'); status = a.expect('STATUS|')
        assert 'm1=Alice:3,Bob:3' in status and 'm2=Carol:3,Dan:3' in status, status
        print('PASS: four clients, two matches, duplicate username, LIST')

        # 3. Bad input and game rules
        a.send('BOGUS'); a.expect('ERROR|BAD_MESSAGE')
        a.send('WORD|only_two_fields'); a.expect('ERROR|BAD_MESSAGE')
        b.send('WORD|' + turn[1] + '|car'); b.expect('ERROR|NOT_YOUR_TURN')
        a.send('WORD|' + turn[1] + '|zzzz'); a.expect('INVALID|')
        word = word_for(turn[3])
        a.send('WORD|' + turn[1] + '|' + word); a.expect('VALID|Alice|'); b.expect('VALID|Alice|')
        turn = b.expect('TURN|').split('|')
        assert turn[2] == 'Bob', turn
        print('PASS: malformed input, wrong turn, invalid word, valid word and turn switch')

        # 4. Timeout: Bob does nothing for 10 seconds and loses a life
        a.expect('BOOM|Bob|2')
        print('PASS: timeout costs a life')

        # 5. Clean QUIT and sudden disconnect -> opponent wins by forfeit
        a.send('QUIT'); b.expect('WIN|Bob|FORFEIT')
        d.sock.shutdown(socket.SHUT_RDWR); d.close(); c.expect('WIN|Carol|FORFEIT')
        print('PASS: clean quit and sudden disconnect, opponent wins')

        # 6. Server still works; finished players can play again
        c.send('LIST'); status = c.expect('STATUS|')
        assert 'Bob' in status and 'Carol' in status and 'Alice' not in status, status
        b.send('READY'); b.expect('WAITING')
        b.send('READY'); b.expect('ERROR|ALREADY_PLAYING')
        c.send('READY'); c.expect('MATCH|'); b.expect('MATCH|')
        print('PASS: server keeps running, LIST updated, READY starts a rematch')
        print('ALL NETWORK TESTS PASSED')
    finally:
        for client in clients:
            client.close()
        server.terminate()
        server.wait()


if __name__ == '__main__':
    run()
