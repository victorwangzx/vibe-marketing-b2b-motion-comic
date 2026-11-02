import unittest
from mandarin_phone_shape import make_rounded_shape


def base(phoneme,last):
    return {'u':'U','y':'U','o':'O','ɤ':'AH','i':'EE','ʨ':'EE'}.get(phoneme,'AH')


class RoundedShapeTest(unittest.TestCase):
    def setUp(self):
        self.shape=make_rounded_shape(base)

    def test_round_vowel(self):
        self.assertEqual(self.shape('ʊ','AH',0,['ʊ']),'U')

    def test_consonant_anticipates_round_vowel(self):
        self.assertEqual(self.shape('k','AH',0,['k','ʰ','ʊ']),'U')
        self.assertEqual(self.shape('x','O',0,['x','u']),'U')
        self.assertEqual(self.shape('ʨ','EE',0,['ʨ','y']),'U')

    def test_open_and_front_vowels_preserved(self):
        self.assertEqual(self.shape('k','U',0,['k','ɤ']),'AH')
        self.assertEqual(self.shape('ʨ','U',0,['ʨ','i']),'EE')

    def test_boundary_does_not_look_into_next_syllable(self):
        self.assertEqual(self.shape('k','O',0,['k',' ','u']),'O')


if __name__=='__main__':
    unittest.main()
