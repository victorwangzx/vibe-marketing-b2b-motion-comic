// Use the composition/program frame, never a Sequence's restarted local frame.
export function eyeStateAtFrame(plan, programFrame) {
 if(!Number.isFinite(programFrame))throw new Error('Global program frame required');
 for(const event of plan.events??[]){
  const p=event.phaseFrames;
  if(programFrame>=p['HALF-closing'][0]&&programFrame<p['HALF-closing'][1])return 'HALF';
  if(programFrame>=p.CLOSED[0]&&programFrame<p.CLOSED[1])return 'CLOSED';
  if(programFrame>=p['HALF-opening'][0]&&programFrame<p['HALF-opening'][1])return 'HALF';
 }
 return 'OPEN';
}
