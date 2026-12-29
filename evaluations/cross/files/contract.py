import unittest

from subject import select_files


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(select_files(['a.csv','b.CSV','a.csv']), ['a.csv','a.csv'])
