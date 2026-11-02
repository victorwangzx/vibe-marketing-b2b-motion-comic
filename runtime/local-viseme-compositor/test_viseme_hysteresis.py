"""Regression checks for the shared frame-rate-aware mouth-state filter."""

from viseme_hysteresis import VisemeHysteresis, suppress_isolated_open


def main():
    hold = VisemeHysteresis(min_open_frames=4)
    assert [hold.select(s) for s in ('REST', 'AH', 'EE', 'O', 'MBP')] == [
        'REST', 'AH', 'AH', 'AH', 'MBP']
    assert suppress_isolated_open(['EE', 'AH', 'REST']) == ['EE', 'EE', 'REST']
    assert suppress_isolated_open(['MBP', 'EE', 'MBP']) == ['MBP', 'MBP', 'MBP']
    assert suppress_isolated_open(['AH', 'U', 'REST']) == ['AH', 'AH', 'REST']
    assert suppress_isolated_open(['REST', 'AH', 'AH', 'MBP']) == [
        'REST', 'AH', 'AH', 'MBP']
    assert suppress_isolated_open(['AH', 'MBP', 'AH']) == ['AH', 'MBP', 'AH']
    print('viseme hysteresis and isolated-open tests passed')


if __name__ == '__main__':
    main()
