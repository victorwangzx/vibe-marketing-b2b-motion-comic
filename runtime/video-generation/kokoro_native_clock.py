"""Raw decoder alignment clock. Never reuse subtitle display-time heuristics.
Alignment limits a search; it does not prove that a sample interval is silent.
"""
SAMPLE_RATE=24000
SAMPLES_PER_FRAME=600

def validate_clock(meta,samples,rate):
 if rate!=SAMPLE_RATE or sum(meta['durations'])*SAMPLES_PER_FRAME!=samples:
  raise ValueError('Raw waveform does not match native decoder-frame clock')
 return {'frameRate':40,'samplesPerFrame':SAMPLES_PER_FRAME,'waveformOriginSample':0,'subtractedFrames':0,'scope':'decoder alignment; not an acoustic silence annotation'}

def token_interval_samples(durations,index):
 if not 0<=index<len(durations):raise ValueError('Invalid native token index')
 return sum(durations[:index])*SAMPLES_PER_FRAME,sum(durations[:index+1])*SAMPLES_PER_FRAME

def require_unmodified_pause_controls(plan):
 if plan.get('nativePauseControl') or any(t.get('prosodyBoundaries') for t in plan.get('turns',[])):
  raise ValueError('Retired pause-control route: manual phoneme insertion/token-zero/duration stretching can generate phonation; production blocked. Diagnostics must stay separate.')
