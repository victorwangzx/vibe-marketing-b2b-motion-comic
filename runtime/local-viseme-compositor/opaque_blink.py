"""Three-cel, visibly complete 0.39s blink without feature ghosting.

The mouth/eye library is a drawing-substitution library.  Blending transparent
RGBA drawings weakens the linework rather than making an in-between drawing.
Keep both eyes in the same cel and switch the whole pair at measured phases:
0.12s closing, 0.08s closed, 0.19s opening. The historical v1 function
returned to OPEN at 0.33s and must not be reused for new renders.
"""


def cel(eyes, time_sec, start_sec):
    delta=time_sec-start_sec
    if delta < 0 or delta >= .39:
        state='OPEN'
    elif delta < .12:
        state='HALF'
    elif delta < .20:
        state='CLOSED'
    else:
        state='HALF'
    return eyes[state],state
