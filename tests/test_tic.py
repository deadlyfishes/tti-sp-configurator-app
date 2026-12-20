import unittest
from tti import tic
from tti.core import fields,edit_script
from tti.qol import location,advanced
from tti.recap import pretty

SOURCE='''troops_in_contact_enable = true
troops_in_contact_allowed_references = {
    "PLAYER",
    --"POINT",
    --"ZONE",
}
troops_in_contact_fixedwing_min_distance = 20
troops_in_contact_fixedwing_max_distance = 40
'''

class TroopsInContact(unittest.TestCase):
    def test_reference_roundtrip(self):
        source=SOURCE.replace('\n','\r\n')
        items=list(fields(source))
        self.assertEqual(len(items),6)
        self.assertEqual(pretty(items[-1],'40'),'40 NM')
        output=edit_script(source,{2:'false',3:'true'})
        self.assertEqual(output,source.replace('"PLAYER"','--"PLAYER"').replace('--"POINT"','"POINT"'))
        self.assertEqual(edit_script(output,{2:'true',3:'false'}),source)
        self.assertEqual(next(fields('other = {\n "PLAYER",\n}')).kind,'pool')

    def test_section(self):
        self.assertEqual(len(tic.CONTROLS),22)
        for key in tic.CONTROLS:
            self.assertEqual(location('Mission Settings.lua',key),(5,'Troops in Contact'))
            self.assertFalse(advanced(key))

    def test_validation(self):
        self.assertFalse(list(tic.errors({})))
        values={f.key:f.value for f in fields(SOURCE)}
        self.assertFalse(list(tic.errors(values)))
        values[tic.REFERENCES+'.PLAYER']='false'
        self.assertEqual(len(list(tic.errors(values))),1)
        for low,high in tic.PAIRS:
            self.assertTrue(list(tic.errors({low:'10',high:'9'})))
            self.assertFalse(list(tic.errors({low:'10',high:'10'})))
        for suffix in ('max_active','min_friendly_infantry','smoke_refresh_seconds'):
            self.assertTrue(list(tic.errors({tic.PREFIX+suffix:'0'})))
