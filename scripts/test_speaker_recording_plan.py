import copy
import unittest
from speaker_recording_plan import build_recordings, require_speaker_recordings, verify_native_capacity
from audio_operation_guard import require_synthesis_operation
from breath_notation import render, require_notation


class SpeakerRecordingTests(unittest.TestCase):
    def setUp(self):
        self.dialogue = [dict(id='D1', role='a', voiceoverText='开始。'),
                         dict(id='D2', role='b', voiceoverText='怎样？'),
                         dict(id='D3', role='a', voiceoverText='把模型做成实物。')]
        compiled = build_recordings(self.dialogue)
        self.plan = dict(executionPolicyVersion=2, recordingPolicyVersion=1,
                         recordingMode='speaker-continuous-v1',
                         audioOperation={'mode': 'generate-complete-turn'},
                         dialogueTurns=self.dialogue, turns=compiled['recordings'])

    def test_complete_role_coverage_and_real_entry(self):
        require_synthesis_operation(self.plan)
        self.assertEqual(len(self.plan['turns']), 2)
        self.assertEqual([s['turnId'] for s in self.plan['turns'][0]['sourceSegments']], ['D1', 'D3'])

    def test_old_fragmented_new_generation_rejected_at_real_entry(self):
        with self.assertRaises(ValueError):
            require_synthesis_operation(dict(executionPolicyVersion=2,
                audioOperation={'mode': 'generate-complete-turn'}, turns=self.dialogue))

    def test_actual_spoken_text_drift_rejected(self):
        self.plan['turns'][0]['voiceoverText'] += '增加承诺。'
        with self.assertRaises(ValueError):
            require_synthesis_operation(self.plan)

    def test_missing_or_duplicated_source_turn_rejected(self):
        self.plan['dialogueTurns'].append(copy.deepcopy(self.dialogue[0]))
        with self.assertRaises(ValueError):
            require_speaker_recordings(self.plan)

    def test_fake_capacity_split_rejected_by_actual_measurement(self):
        originals = self.plan['turns'][0]['sourceSegments']
        requests = []
        for i, segment in enumerate(originals):
            text = segment['text']
            requests.append(dict(id=f'A{i}', role='a', voiceoverText=text,
                sourceSegments=[dict(turnId=segment['turnId'], startChar=0, endChar=len(text), text=text)]))
        self.plan['turns'] = requests + [self.plan['turns'][1]]
        with self.assertRaises(ValueError):
            require_speaker_recordings(self.plan)
        self.plan['recordingSplits'] = {'a': dict(reason='native-context-limit',
            measurementSource='native-g2p', joinedNativeUnits=99, nativeLimit=10)}
        require_speaker_recordings(self.plan)
        with self.assertRaises(ValueError):
            verify_native_capacity(self.plan, len, limit=510)

    def test_authorized_late_repair_scope_not_expanded(self):
        plan = dict(audioOperation={'mode': 'reread-scoped-segment'})
        require_speaker_recordings(plan)  # Existing repair guard still validates its own evidence.

    def test_source_micro_pause_cannot_disappear_in_role_batch(self):
        self.dialogue[0]['boundaries'] = [dict(afterChar=1, punctuation='', type='semantic',
            targetMs=40, minMs=30, maxMs=50)]
        self.plan['turns'] = build_recordings(self.dialogue)['recordings']
        require_speaker_recordings(self.plan)
        self.plan['turns'][0]['boundaries'] = []
        with self.assertRaises(ValueError):
            require_speaker_recordings(self.plan)

    def test_visible_notation_covers_punctuation_and_semantic_boundary(self):
        text = '学校的学生，完成了。'
        bounds = [dict(afterChar=3, type='semantic', punctuation=''),
                  dict(afterChar=6, type='connect', punctuation='，'),
                  dict(afterChar=10, type='sentence', punctuation='。')]
        notation = render(text, bounds)
        self.assertEqual(notation, '学校的ˑ学生，｜完成了。■')
        require_notation(dict(breathNotationRequired=True, turns=[dict(id='D',
            voiceoverText=text, boundaries=bounds, breathNotation=notation)]))
        with self.assertRaises(ValueError):
            render(text, bounds[:-1])
        with self.assertRaises(ValueError):
            require_notation(dict(breathNotationRequired=True, turns=[dict(id='D',
                voiceoverText=text, boundaries=bounds, breathNotation='完成了。■')]))


if __name__ == '__main__':
    unittest.main()
