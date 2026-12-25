"""Stop a correction audition when planned pauses were skipped. No acoustic guessing."""
import math

def calibration_errors(plan,report):
    sr=report.get('sampleRate');rows=report.get('boundaries',[]);errors=[]
    if not isinstance(sr,int) or sr<=0:return ['missing actual sample rate']
    actual={}
    for row in rows:
        key=(row.get('turnId'),row.get('afterChar'))
        if key in actual:errors.append(f'duplicate measured boundary {key}')
        actual[key]=row
    for turn in plan['turns']:
        for b in turn['boundaries']:
            key=(turn['id'],b['afterChar']);row=actual.get(key)
            if row is None:errors.append(f'{turn["id"]} afterChar={b["afterChar"]}: required pause has no measurement');continue
            a,z=row.get('outputStartSample'),row.get('outputEndSample');value=row.get('actualMs')
            if not isinstance(a,int) or not isinstance(z,int) or not 0<=a<=z:
                errors.append(f'{key}: invalid measured sample interval');continue
            if report.get('sampleCount') is not None and z>report['sampleCount']:
                errors.append(f'{key}: measured interval exceeds actual assembled samples');continue
            measured=(z-a)*1000/sr
            if not isinstance(value,(int,float)) or not math.isfinite(value) or abs(value-measured)>1000/sr:
                errors.append(f'{key}: claimed milliseconds disagree with output samples');continue
            if not b['minMs']<=measured<=b['maxMs']:errors.append(f'{key}: measured{measured:g}ms outside{b["minMs"]}..{b["maxMs"]}ms')
        for required in turn.get('userRequiredBoundaries',[]):
            if not any(b['afterChar']==required for b in turn['boundaries']):errors.append(f'{turn["id"]}: user-required boundary omitted from plan: {required}')
    for warning in report.get('unresolvedUnexpectedPauses',[]):
        errors.append(f'{warning.get("turnId","?")}: unresolved pause check: {warning.get("reason","unknown")}')
    return errors

def require_calibrated_audition(plan,report):
    errors=calibration_errors(plan,report)
    if errors:raise ValueError('PAUSE CALIBRATION FAILED; no corrected audition export:\n'+'\n'.join(errors))
