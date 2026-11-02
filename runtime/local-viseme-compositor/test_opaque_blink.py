"""Boundary regression for the approved 0.39-second three-cel blink."""

from opaque_blink import cel


def test_approved_blink_phases():
    eyes = {state: state for state in ('OPEN', 'HALF', 'CLOSED')}
    start = 2.0
    expected = [(-.001, 'OPEN'), (0, 'HALF'), (.119, 'HALF'),
                (.12, 'CLOSED'), (.199, 'CLOSED'), (.20, 'HALF'),
                (.389, 'HALF'), (.39, 'OPEN')]
    for delta, state in expected:
        assert cel(eyes, start+delta, start) == (state, state), (delta, state)


if __name__ == '__main__':
    test_approved_blink_phases()
    print('PASS: 0.12s closing + 0.08s closed + 0.19s opening')
