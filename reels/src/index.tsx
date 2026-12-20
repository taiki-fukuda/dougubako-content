import React from 'react';
import {Composition, registerRoot} from 'remotion';
import {FPS, Reel, ReelProps, totalFrames} from './Reel';

const sample: ReelProps = {scenes: [{type: 'clip', dur: 2, texts: [{style: 'pop', lines: [['サンプル']]}]}]};

const Root: React.FC = () => (
  <Composition
    id="Reel"
    component={Reel as unknown as React.FC<Record<string, unknown>>}
    fps={FPS}
    width={1080}
    height={1920}
    durationInFrames={60}
    defaultProps={sample as unknown as Record<string, unknown>}
    calculateMetadata={({props}) => ({durationInFrames: Math.max(1, totalFrames(props as unknown as ReelProps))})}
  />
);
registerRoot(Root);
