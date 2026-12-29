import unittest

from subject import rebate


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(rebate(9), 1)
        self.assertEqual(rebate(10), 2)
