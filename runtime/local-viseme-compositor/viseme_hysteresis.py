"""Frame-rate-aware viseme hold without delaying measured silent/closed sounds.

The input remains the frozen-audio phoneme/coarticulation proposal.  Only
one-frame non-closure flicker is suppressed; REST/MBP are never skipped.
"""


class VisemeHysteresis:
    def __init__(self, min_open_frames=4, closed=("REST", "MBP")):
        if min_open_frames < 1:
            raise ValueError("min_open_frames must be positive")
        self.min_open_frames = min_open_frames
        self.closed = frozenset(closed)
        self.state = None
        self.held = 0

    def select(self, proposal):
        if self.state is None:
            self.state = proposal
            self.held = 1
        elif proposal == self.state:
            self.held += 1
        elif proposal in self.closed or self.state in self.closed or self.held >= self.min_open_frames:
            # Preserve real silence/MBP; reopen on the first voiced frame.
            self.state = proposal
            self.held = 1
        else:
            self.held += 1
        return self.state


def suppress_isolated_open(states, open_states=("AH", "EE", "O", "U")):
    """Remove a one-frame open-viseme flash after phoneme-timed selection.

    This only changes a non-closure state that lasts exactly one frame.
    Measured REST/MBP frames remain untouched. Prefer the adjacent voiced
    shape when there is one; otherwise stay closed for the 1/24-second blip.
    The caller must save the adjusted schedule as the rendered frame trace.
    """
    result = list(states)
    voiced = frozenset(open_states)
    for index in range(1, len(states) - 1):
        state = states[index]
        if state not in voiced or states[index - 1] == state or states[index + 1] == state:
            continue
        before, after = states[index - 1], states[index + 1]
        result[index] = before if before in voiced else after if after in voiced else before
    return result
