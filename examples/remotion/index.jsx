import React from 'react';
import {registerRoot,Composition,AbsoluteFill,Sequence,Img,Audio,staticFile,useCurrentFrame} from 'remotion';
import spec from './timeline.json';

// All geometry, timing and font choices are project inputs, not hidden defaults.
const Film=()=>{const frame=useCurrentFrame();return <AbsoluteFill style={{backgroundColor:spec.background}}>
  {spec.audio&&<Audio src={staticFile(spec.audio)}/>}
  {spec.shots.map(s=><Sequence key={s.id} from={s.from} durationInFrames={s.duration}>
    <AbsoluteFill>{s.image&&<Img src={staticFile(s.image)} style={{width:'100%',height:'100%',objectFit:s.fit}}/>}
    {(s.layers||[]).map(l=>{const src=l.frames?l.frames[frame-s.from]:l.image;return src?<Img key={l.id} src={staticFile(src)} style={{position:'absolute',left:l.x,top:l.y,width:l.width,height:l.height}}/>:null;})}
    </AbsoluteFill></Sequence>)}
  {spec.captions.map(c=><Sequence key={c.id} from={c.from} durationInFrames={c.duration}>
    <div style={{position:'absolute',...c.style}}>{c.text}</div></Sequence>)}
  <style>{spec.fonts.map(f=>`@font-face{font-family:"${f.family}";src:url("${staticFile(f.file)}");font-weight:${f.weight};}`).join('\n')}</style>
</AbsoluteFill>};
registerRoot(()=> <Composition id="Comic" component={Film} width={spec.width} height={spec.height} fps={spec.fps} durationInFrames={spec.duration}/>);
