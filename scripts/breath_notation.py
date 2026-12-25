"""Render every planned boundary, including unpunctuated micro-pauses.

Timing values belong to the existing segmented-v2 validator, not this renderer.
"""
SYMBOLS = {'semantic': 'ˑ', 'enumeration': '／', 'connect': '｜',
           'explain': '‖', 'clause': '┆', 'sentence': '■'}


def render(text, boundaries):
    positions = {}
    for boundary in boundaries:
        position = boundary['afterChar']
        if not isinstance(position, int) or not 0 < position <= len(text) or position in positions:
            raise ValueError('Invalid or duplicate notation boundary')
        if boundary.get('punctuation') and text[position - 1] != boundary['punctuation']:
            raise ValueError('Notation punctuation differs from actual text')
        positions[position] = SYMBOLS[boundary['type']]
    expected = {i + 1 for i, value in enumerate(text) if value in '，、：；。？！,.:;!?'}
    if not expected.issubset(positions):
        raise ValueError('Notation omits a punctuation pause')
    return ''.join(char + positions.get(i + 1, '') for i, char in enumerate(text))


def require_notation(plan):
    if not plan.get('breathNotationRequired'):
        return
    for turn in plan['turns']:
        if turn.get('breathNotation') != render(turn['voiceoverText'], turn['boundaries']):
            raise ValueError('Visible breath notation differs from actual full boundary plan: ' + turn['id'])
