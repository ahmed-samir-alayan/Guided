import unittest


class Courses(unittest.TestCase):
    def test_placeholder_store_loads(self):
        from desk.store import load
        self.assertIn("c1", load()["courses"])
