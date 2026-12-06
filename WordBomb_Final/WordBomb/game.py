"""Game rules; all changes are made by the server under its lock."""
from pathlib import Path
import random

WORDS = set(Path(__file__).with_name('words.txt').read_text().splitlines())
PROMPTS = ['AR', 'ST', 'IN', 'ER', 'AN', 'CH', 'TH', 'EA', 'OR', 'AT']
SECONDS = 10   # time per turn
LIVES = 3      # lives per player

class Match:
    def __init__(self, number, first, second):
        self.number = number
        self.players = [first, second]
        self.lives = {first: LIVES, second: LIVES}
        self.used = set()
        self.index = 0
        self.turn = 0
        self.timer = None
        self.prompt = ''

    def next_turn(self):
        self.turn += 1
        self.prompt = random.choice(PROMPTS)
        return self.players[self.index]

    def check(self, word):
        if self.prompt.lower() not in word:
            return 'NO_PROMPT'
        if word not in WORDS:
            return 'NOT_A_WORD'
        if word in self.used:
            return 'USED'
        return ''

    def switch(self):
        self.index = 1 - self.index
