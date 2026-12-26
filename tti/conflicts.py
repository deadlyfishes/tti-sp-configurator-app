"""Optional country matchups for Red pools. These are gameplay approximations.

Each side lists a small set of representative DCS types, never template IDs.
The mission still determines which types can spawn for each role and side.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Force:
    countries: str
    types: frozenset


def force(countries, types):
    return Force(countries, frozenset(types.split('|')))


germany = force('Germany', 'Bf-109K-4|FW-190D9|Ju-88A4|Sd_Kfz_251|Pz_IV_H|Pz_V_Panther_G|Tiger_I|Tiger_II_H|Blitz_36-6700A|soldier_mauser98|flak18')
usa = force('United States', 'F4U-1D|P-51D-30-NA|P-47D-30|B-17G|M4_Sherman|M2A1_halftrack|soldier_wwii_us')
iraq = force('Iraq', 'MiG-21Bis|MiG-23MLD|MiG-25PD|Mirage-F1CH|Su-17M4|Su-25|Mi-8MT|Mi-24V|T-55|T-72B|BMP-1|BTR-60|BRDM-2|ZU-23 Emplacement|ZSU-23-4 Shilka')
gulf_iraq = Force('Iraq',iraq.types | frozenset(('MiG-29A','Su-24M','BMP-2')))

# First force is the suggested opponent. Either side can be chosen as Red.
MATCHUPS = {
    'WW2': (
        ('Western Europe • 1944–45', germany,
         force('United States and United Kingdom','P-51D-30-NA|P-47D-30|B-17G|A-20G|SpitfireLFMkIX|MosquitoFBMkVI|M4_Sherman|M2A1_halftrack|Bedford_MWD|soldier_wwii_us|soldier_wwii_br_01|bofors40')),
        ('Eastern Front • 1941–45', germany,
         force('Soviet Union','I-16|La-7|A-20G|T-34-85|M4_Sherman|soldier_wwii_sov')),
        ('Pacific • 1941–45',
         force('Japan','Type_98_So_Da|Type_89_I_Go|Type_98_Ke_Ni|Type_94_25mm_AA_Truck|Type_96_25mm_AA|A6M5|A6M2'),usa),
    ),
    'Korean War': (
        ('Korea • 1950–53',
         force('North Korea and China','MiG-15bis|T-34-85'),
         force('South Korea and United States','F-86F Sabre|P-51D-30-NA|F4U-1D|M4_Sherman|M2A1_halftrack|bofors40')),
    ),
    'Cold War': (
        ('Arab–Israeli War • 1973',
         force('Egypt and Syria','MiG-21Bis|MiG-19P|Mi-8MT|T-55|BMP-1|BTR-60|PT_76|BRDM-2|ZU-23 Emplacement|ZSU-23-4 Shilka'),
         force('Israel','F-4E-45MC|M-60|M-113|M4_Sherman|M2A1_halftrack')),
        ('Iran–Iraq War • 1980–88', iraq,
         force('Iran','F-14A-135-GR|F-4E-45MC|F-5E-3|CH-47D|M-60|M-113|T-55|bofors40')),
    ),
    'Modern': (
        ('Gulf War • 1991', gulf_iraq,
         force('United States and United Kingdom','A-10C|A6E|F-14A-135-GR|F-15C|F-15E|F-16C_50|FA-18C_hornet|F-117A|B-52H|Tornado GR4|CH-47D|UH-60A|M-1 Abrams|M-2 Bradley|M-113|Hummer|M-109|MLRS')),
        ('Russia–Ukraine • 2022',
         force('Russia','Su-25|Su-27|Su-30|Su-34|Su-24M|MiG-31|Tu-22M3|Tu-95MS|Mi-8MT|Mi-24V|Mi-28N|T-72B|T-72B3|T-80B|T-90|BMP-2|BMP-3|BTR-82A|BTR-80|MTLB|Grad|Ural-375'),
         force('Ukraine','MiG-29A|MiG-29S|Su-25|Su-27|Su-24M|Mi-8MT|Mi-24V|T-72B|CHAP_T64BV|BMP-1|BMP-2|BTR-80|MTLB|Grad|Hummer|M-113')),
    ),
}
