import unittest
from game import Match

class RulesTest(unittest.TestCase):
    def test_words(self):
        match = Match(1, 'Alice', 'Bob')
        match.prompt = 'AR'
        self.assertEqual(match.check('car'), '')
        self.assertEqual(match.check('dog'), 'NO_PROMPT')
        self.assertEqual(match.check('arzzzzzz'), 'NOT_A_WORD')
        match.used.add('car')
        self.assertEqual(match.check('car'), 'USED')

    def test_turn(self):
        match = Match(1, 'Alice', 'Bob')
        self.assertEqual(match.next_turn(), 'Alice')
        match.switch()
        self.assertEqual(match.next_turn(), 'Bob')
        self.assertEqual(match.turn, 2)

if __name__ == '__main__':
    unittest.main()
