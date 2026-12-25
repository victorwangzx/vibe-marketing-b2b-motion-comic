"""Bind production anchors to an original-only observation, before image writes.

This checks provenance and coordinate consumption, not anatomical judgment.
The observer must inspect native original/source PNGs; JSON cannot prove that.
"""
from pathlib import Path
import hashlib
import json
from PIL import Image


def require(config):
    record = config.get('independentSemanticAnchorObservation')
    if not record:
        if config.get('semanticAnchorObservationRequired'):
            raise ValueError('Semantic anchors: independent original-only observation missing')
        return None  # Unmodified, previously approved registrations keep their scope.

    def check(ok, message):
        if not ok:
            raise ValueError('Semantic anchors: ' + message)

    def bound(item):
        path = Path(item['file']).resolve()
        check(hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], 'stale observation dependency')
        return path

    book_path = bound(record)
    book = json.loads(book_path.read_text())
    check(book.get('basis') == 'independent-original-native-pixel-observation' and
          book.get('derivedFromRegistration') is False, 'original-only observation required')
    original = bound(book['originalScene'])
    check(original == Path(config['scene']).resolve(), 'wrong original image')
    check(list(Image.open(original).size) == book['nativeCanvas'], 'native canvas differs')
    check(book.get('mouthCornerDefinition') and book.get('eyeCornerDefinition'), 'homologous anatomical definitions missing')
    check(book.get('inspectedEvidence') and book.get('findings'), 'native inspection evidence missing')
    for item in book['inspectedEvidence']:
        bound(item)
    # Exact consumption is separate from the observer's honest pixel uncertainty.
    check(config['targetMouthCorners'] == book['mouthCorners'], 'mouth targets differ from independently observed lip corners')
    check(config['targetEyeReferences'] == book['eyeOuterCanthi'], 'eye targets differ from independently observed lid junctions')
    selection = json.loads(bound(config['featureSelection']).read_text())
    check(selection['targetMouthCorners'] == book['mouthCorners'] and
          selection['targetEyeReferences'] == book['eyeOuterCanthi'], 'selection differs from original-only authority')
    guide = json.loads(bound(config['originalReferenceGuide']).read_text())
    for component, labels in [('mouth', ['L', 'R']), ('eyes', ['leftOuter', 'rightOuter'])]:
        item = guide['components'][component]
        source_path = Path(item['sourceGuide'])
        check(hashlib.sha256(source_path.read_bytes()).hexdigest() == item['sourceGuideSha256'], 'frozen source guide changed')
        source = json.loads(source_path.read_text())
        expected = [source['landmarks'][label] for label in labels]
        if component == 'mouth':
            geometry = json.loads((source_path.parent / 'geometry.json').read_text())['states']['REST']
            actual = [geometry['mouthLeft'], geometry['mouthRight']]
        else:
            actual = config['sourceEyeReferences']
        check(actual == expected, 'production source anchors differ from frozen homologous guide')
    return {'passed': True, 'observation': record, 'scope': 'original-only binding and exact consumption',
            'limits': 'Does not certify anatomical semantics, honest independent authorship or visual naturalness.'}
