import unittest
from tti.compatibility import VERSION,inspect,updates,version_key
from tti.core import fields

BLOCK="""tti_mission_version = "2.8.2a"
tti_mission_status = "TEST"
tti_mission_revision = 2
tti_configurator_min_version = "0.18"
tti_configurator_format = 1"""


class CompatibilityTest(unittest.TestCase):
    def test_states(self):
        self.assertEqual(inspect(BLOCK).state,'Compatible test build')
        self.assertEqual(inspect(BLOCK.replace('TEST','RELEASE')).state,'Compatible')
        self.assertEqual(inspect(BLOCK.replace('0.18',VERSION)).state,'Compatible test build')
        self.assertEqual(inspect(BLOCK.replace('0.18','99.0')).state,'Update configurator')
        self.assertEqual(inspect(BLOCK.replace('format = 1','format = 0')).state,'Update mission')
        self.assertEqual(inspect(BLOCK.replace('format = 1','format = 2')).state,'Update configurator')
        self.assertEqual(inspect('--[[\n'+BLOCK+'\n]]').state,'Unverified')
        self.assertTrue(inspect(BLOCK+'\n'+BLOCK).blocked)
        self.assertTrue(inspect(BLOCK.replace('TEST','XX')).blocked)
        self.assertFalse(list(fields(BLOCK)))

    def test_blank_release_revision(self):
        blank = BLOCK.replace('revision = 2', 'revision = ""')
        release = blank.replace('TEST', 'RELEASE')
        self.assertEqual(inspect(release).state, 'Compatible')
        self.assertTrue(inspect(blank).blocked)
        self.assertTrue(inspect(release.replace('""', '[[text]]')).blocked)
        self.assertTrue(inspect(release.replace('format = 1', 'format = ""')).blocked)

    def test_numeric_versions(self):
        self.assertGreater(version_key('v0.18a'),version_key('0.18'))
        self.assertGreater(version_key('2.10.1'),version_key('2.9.9a'))
        manifest={'configurator':'0.18a','mission_test':{'version':'2.8.2a','revision':10}}
        self.assertIn('Newer test available',updates(manifest,inspect(BLOCK))[-1])
        release=inspect(BLOCK.replace('TEST','RELEASE'))
        self.assertNotIn('Newer test available',str(updates(manifest,release)))
        manifest['mission_release']='2.8.2a'
        self.assertIn('now released',str(updates(manifest,inspect(BLOCK),'v0.18a')))
        self.assertIn('unavailable',str(updates(None,release)))
