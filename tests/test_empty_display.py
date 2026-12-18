import unittest
from tti.store_catalog import label,load
class EmptyDisplayTest(unittest.TestCase):
    def test_empty_labels(self):
        catalog=load()
        self.assertEqual(label(None,catalog),'Empty')
        self.assertEqual(label('<CLEAN>',catalog),'Empty (explicit CLEAN)')
        self.assertNotEqual(label(None,catalog),label('<CLEAN>',catalog))
