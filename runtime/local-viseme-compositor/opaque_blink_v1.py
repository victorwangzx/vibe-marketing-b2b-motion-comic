"""Frozen v1.5 blink timing for reproducible historical scene rendering.

This was labeled 0.39s but visibly returned to OPEN at 0.33s. New work should
use opaque_blink.py with the approved 0.12/0.08/0.19 phase split.
"""


def cel(eyes, time_sec, start_sec):
    delta=time_sec-start_sec
    if delta < 0 or delta >= .39:
        state='OPEN'
    elif delta < .06:
        state='HALF'
    elif delta < .20:
        state='CLOSED'
    elif delta < .33:
        state='HALF'
    else:
        state='OPEN'
    return eyes[state],state
