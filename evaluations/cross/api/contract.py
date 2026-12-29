import unittest

from subject import upload


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(upload({}), ({'accepted': False}, 401))
        self.assertEqual(upload({'token':'x'}), ({'accepted': True}, 201))
