import unittest,hashlib
from types import SimpleNamespace
from kokoro_effective_reading import require_effective_readings
from misaki.zh import ZHG2P

class EffectiveReadingTests(unittest.TestCase):
    def plan(self):
        text='先教学生。'
        return {'effectiveReadingReviewRequired':True,'turns':[{'id':'R','voiceoverText':text,'reviewedSurfaceReading':{'textSha256':hashlib.sha256(text.encode()).hexdigest(),'surfacePinyin':['xian1','jiao1','xue2','sheng1']}}]}
    def test_wrong_effective_word_is_blocked_before_decoder(self):
        wrong=''.join(ZHG2P.py2ipa(p) for p in ['xian1','jiao4','xue2','sheng1'])+'.'
        with self.assertRaises(ValueError):require_effective_readings(self.plan(),SimpleNamespace(g2p=lambda text:(wrong,None)))
    def test_correct_full_context_matches(self):
        actual=' '.join(ZHG2P.py2ipa(p) for p in ['xian1','jiao1','xue2','sheng1'])+'.'
        result=require_effective_readings(self.plan(),SimpleNamespace(g2p=lambda text:(actual,None)))
        self.assertEqual(result[0]['id'],'R')
    def test_stale_text_binding_is_rejected(self):
        plan=self.plan();plan['turns'][0]['voiceoverText']='先教老师。'
        with self.assertRaises(ValueError):require_effective_readings(plan,SimpleNamespace(g2p=lambda text:('',None)))

if __name__=='__main__':unittest.main()
