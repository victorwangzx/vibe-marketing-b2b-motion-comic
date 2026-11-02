"""Conservative rounded-vowel anticipation for the local 2D viseme pipeline.

The caller supplies its existing role-neutral phoneme-to-viseme function. This
helper changes only /ʊ/ and consonants k/x/ʨ directly followed by a vowel;
it does not generate art or decide a character's facial style.
"""

VOWELS=frozenset(('a','ɑ','æ','e','ɤ','ə','ɨ','ɻ','ɛ','ʌ','ɐ',
                  'i','j','ɪ','u','ʊ','o','ɔ','y','ɥ','w'))
SKIP=frozenset(('ʰ','ˈ','ˌ'))


def make_rounded_shape(base_shape):
    def rounded_shape(phoneme,last,index,phonemes):
        if phoneme=='ʊ':
            return 'U'
        if phoneme in ('k','x','ʨ'):
            future=next((item for item in phonemes[index+1:] if item not in SKIP),None)
            if future in VOWELS:
                return 'U' if future=='ʊ' else base_shape(future,last)
            if phoneme=='ʨ':
                return base_shape(phoneme,last)
            return last if last not in ('REST','MBP') else 'EE'
        return base_shape(phoneme,last)
    return rounded_shape
