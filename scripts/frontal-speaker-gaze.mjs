// Production prompt constraint; never a generated-image acceptance claim.
export function frontalSpeakerGaze(shot,sections={}) {
 if(!shot?.speaker||shot.faceView!=='front')return '';
 const size=String(shot.shotSize??'').toLowerCase();
 if(['wide','wide-shot','extreme-wide','extreme-wide-shot','全景','大全景','medium','medium-shot','中景'].includes(size)&&shot.addressee&&shot.visibleRoles?.includes(shot.addressee))
  return `FRONTAL RELATIONSHIP SHOT: ${shot.speaker} speaks to ${shot.addressee} at the assigned seat, not to the audience. Keep both eyes and mouth readable from the nearly frontal camera. Use natural head and gaze alignment toward the listener or shared material; do not artificially slide the pupils sideways. `;
 const text=Object.values(sections).join('\n');
 if(/gaze\s+(?:slightly\s+)?camera[- ](?:left|right)|(?:look|gaze)\s+(?:slightly\s+)?(?:to\s+)?(?:the\s+)?(?:left|right)|正脸[^。\n]*(?:斜视|侧向凝视|看向画外)/i.test(text))
  throw Error('Frontal speaker gaze must address the camera; remove lateral/offscreen pupil direction from actual production input');
 return 'FRONTAL SPEAKER: the camera represents the viewing/addressee axis. Both eyes look naturally directly into the camera. Center the pupils naturally; do not shift them sideways to represent an offscreen listener. ';
}
