// Text styles for reels. Every style takes the same "lines" format:
//   lines: [ ["普通の文字", {"t": "強調", "hl": true}, "続き"], ["2行目"] ]
// Pick a different style mix each day (see reels/STYLE.md).
import React from 'react';
import {Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export type Seg = string | {t: string; hl?: boolean};
export type TextSpec = {
  style: 'pop' | 'type' | 'hand' | 'label' | 'sub' | 'stamp';
  lines: Seg[][];
  at?: number;          // seconds from scene start
  top?: number;         // px from top (default depends on style)
  size?: number;        // base font size
  variant?: string;     // type: note | search | terminal ; hand: white | ink | marker
  align?: 'center' | 'left';
};
export type Theme = {accent: string; mark: string};

export const SANS = 'NJP';
export const HANDS: Record<string, string> = {klee: 'KLEE', yomogi: 'YOMOGI', kurenaido: 'KURE'};

const seg = (s: Seg) => (typeof s === 'string' ? {t: s, hl: false} : {t: s.t, hl: !!s.hl});
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const stroke = (w: number, c = '#000'): React.CSSProperties => ({WebkitTextStroke: `${w}px ${c}`, paintOrder: 'stroke fill'});

// ------------------------------------------------------------ pop
const Pop: React.FC<{s: TextSpec; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const size = s.size ?? 74;
  let i = 0;
  return (
    <div style={{position: 'absolute', top: s.top ?? 420, left: 30, right: 30, textAlign: s.align ?? 'center', fontFamily: SANS, fontWeight: 900}}>
      {s.lines.map((line, li) => (
        <div key={li} style={{lineHeight: 1.28, whiteSpace: 'nowrap'}}>
          {line.map(seg).map((g, gi) => {
            const d = 2 + i++ * 3;
            const p = spring({frame: f - d, fps, config: {damping: 11, stiffness: 180, mass: .6}});
            const sz = g.hl ? size * 1.12 : size;
            const band = interpolate(f - d - 4, [0, 7], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
            return (
              <span key={gi} style={{display: 'inline-block', position: 'relative', fontSize: sz, color: g.hl ? th.accent : '#fff',
                transform: `translateY(${(1 - p) * 40}px) scale(${.6 + .4 * p})`, opacity: Math.min(1, p * 1.5), ...stroke(14)}}>
                {g.hl && <span style={{position: 'absolute', left: -6, right: -6, bottom: -sz * .04, height: sz * .14, background: th.mark,
                  transformOrigin: 'left', transform: `scaleX(${band})`, zIndex: -1, borderRadius: 4}} />}
                {g.t}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

// ------------------------------------------------------------ type (keyboard typing)
export const typeFrames = (s: TextSpec) => s.lines.reduce((a, l) => a + l.map(seg).reduce((b, g) => b + [...g.t].length, 0), 0) * 2 + 6;
const Type: React.FC<{s: TextSpec; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame();
  const v = s.variant ?? 'note';
  const size = s.size ?? (v === 'terminal' ? 50 : 58);
  const shown = Math.max(0, Math.floor((f - 4) / 2));
  let n = 0;
  const caretOn = Math.floor(f / 8) % 2 === 0;
  const done = shown >= typeFrames(s) / 2;
  const box: React.CSSProperties =
    v === 'terminal' ? {background: 'rgba(14,17,22,.92)', color: '#E6E6E6', borderRadius: 22, padding: '70px 44px 40px', fontFamily: SANS, fontWeight: 700, textAlign: 'left'}
    : v === 'search' ? {background: '#fff', color: '#202124', borderRadius: 999, padding: '28px 44px 28px 104px', fontFamily: SANS, fontWeight: 500, textAlign: 'left', boxShadow: '0 12px 40px rgba(0,0,0,.35)'}
    : {background: 'rgba(255,255,255,.96)', color: '#1d1d1f', borderRadius: 26, padding: '40px 44px', fontFamily: SANS, fontWeight: 700, textAlign: 'left', boxShadow: '0 16px 50px rgba(0,0,0,.35)'};
  const pop = interpolate(f, [0, 6], [.85, 1], {...clamp, easing: Easing.out(Easing.back(2))});
  let caretPlaced = false;
  return (
    <div style={{position: 'absolute', top: s.top ?? 430, left: 70, right: 70, transform: `scale(${pop})`, opacity: interpolate(f, [0, 4], [0, 1], clamp)}}>
      <div style={{...box, position: 'relative', fontSize: size, lineHeight: 1.45}}>
        {v === 'terminal' && <div style={{position: 'absolute', top: 24, left: 28, display: 'flex', gap: 12}}>
          {['#FF5F57', '#FEBC2E', '#28C840'].map((c) => <i key={c} style={{width: 20, height: 20, borderRadius: 10, background: c, display: 'block'}} />)}</div>}
        {v === 'search' && <svg style={{position: 'absolute', left: 40, top: '50%', marginTop: -24}} width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#5f6368" strokeWidth="2.4"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M16 16l5 5" /></svg>}
        {s.lines.map((line, li) => (
          <div key={li}>
            {v === 'terminal' && <span style={{color: '#6CD98B'}}>{'$ '}</span>}
            {line.map(seg).map((g, gi) => {
              const chars = [...g.t];
              const vis = chars.slice(0, Math.max(0, shown - n)).join('');
              const start = n; n += chars.length;
              const caretHere = !caretPlaced && shown < n && shown >= start;
              if (caretHere) caretPlaced = true;
              return (
                <span key={gi} style={{color: g.hl ? (v === 'terminal' ? '#F29A55' : th.mark) : undefined, fontWeight: g.hl ? 900 : undefined}}>
                  {vis}{caretHere && <span style={{display: 'inline-block', width: 4, height: size * 1.05, background: v === 'terminal' ? '#E6E6E6' : '#1a73e8', verticalAlign: 'middle', marginLeft: 2}} />}
                </span>
              );
            })}
            {li === s.lines.length - 1 && done && caretOn && <span style={{display: 'inline-block', width: 4, height: size * 1.05, background: v === 'terminal' ? '#E6E6E6' : '#1a73e8', verticalAlign: 'middle', marginLeft: 2}} />}
          </div>
        ))}
      </div>
    </div>
  );
};

// ------------------------------------------------------------ hand (handwritten)
const wobble = (w: number, h: number) => {
  // a slightly uneven hand-drawn loop around a word
  const pts: string[] = [];
  for (let k = 0; k <= 40; k++) {
    const a = (k / 40) * Math.PI * 2.15 - .4;
    const r = 1 + .05 * Math.sin(a * 3.1) + (k / 40) * .06;
    pts.push(`${(w / 2 + Math.cos(a) * w * .56 * r).toFixed(1)},${(h / 2 + Math.sin(a) * h * .62 * r).toFixed(1)}`);
  }
  return 'M' + pts.join(' L');
};
const Hand: React.FC<{s: TextSpec; th: Theme; font: string}> = ({s, th, font}) => {
  const f = useCurrentFrame();
  const v = s.variant ?? 'white';
  const size = s.size ?? 78;
  const ink = v === 'ink' ? '#1F2A44' : v === 'marker' ? '#111' : '#fff';
  const card: React.CSSProperties = v === 'ink' ? {background: '#FBF8F1', borderRadius: 8, padding: '46px 40px', boxShadow: '0 14px 40px rgba(0,0,0,.35)', transform: 'rotate(-2deg)',
    backgroundImage: 'repeating-linear-gradient(transparent 0 86px, rgba(70,110,180,.22) 86px 88px)'} : {};
  const perLine = 14;
  return (
    <div style={{position: 'absolute', top: s.top ?? 400, left: 60, right: 60}}>
      <div style={{...card, textAlign: s.align ?? 'center'}}>
        {s.lines.map((line, li) => {
          const p = interpolate(f - 3 - li * perLine, [0, perLine], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
          return (
            <div key={li} style={{fontFamily: font, fontSize: size, lineHeight: 1.3, color: ink, whiteSpace: 'nowrap',
              clipPath: `inset(-20% ${100 - p * 100}% -20% -5%)`, transform: `rotate(${(li % 2 ? .8 : -1.2)}deg)`,
              textShadow: v === 'white' ? '0 3px 14px rgba(0,0,0,.65), 0 0 2px rgba(0,0,0,.9)' : undefined,
              background: v === 'marker' ? 'transparent' : undefined}}>
              {line.map(seg).map((g, gi) => {
                const draw = interpolate(f - 3 - (li + 1) * perLine, [0, 12], [1, 0], {...clamp, easing: Easing.out(Easing.quad)});
                return (
                  <span key={gi} style={{position: 'relative', display: 'inline-block',
                    background: v === 'marker' && g.hl ? `linear-gradient(transparent 55%, ${th.accent} 55% 92%, transparent 92%)` : v === 'marker' ? 'rgba(255,255,255,.92)' : undefined,
                    padding: v === 'marker' ? '0 8px' : undefined}}>
                    {g.t}
                    {g.hl && v !== 'marker' && (
                      <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width="100%" height="100%" viewBox={`0 0 ${g.t.length * size} ${size * 1.3}`} preserveAspectRatio="none">
                        <path d={wobble(g.t.length * size, size * 1.3)} fill="none" stroke={th.mark} strokeWidth={7} strokeLinecap="round" vectorEffect="non-scaling-stroke"
                          pathLength={1} strokeDasharray={1} strokeDashoffset={draw} />
                      </svg>
                    )}
                  </span>
                );
              })}
            </div>
          );
        })}
      </div>
    </div>
  );
};

// ------------------------------------------------------------ label (news-caption boxes)
const Label: React.FC<{s: TextSpec; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const size = s.size ?? 62;
  return (
    <div style={{position: 'absolute', top: s.top ?? 430, left: 60, right: 60, display: 'flex', flexDirection: 'column', alignItems: s.align === 'center' ? 'center' : 'flex-start', gap: 14}}>
      {s.lines.map((line, li) => {
        const p = spring({frame: f - li * 5, fps, config: {damping: 16, stiffness: 170}});
        return (
          <div key={li} style={{background: li === 0 ? '#111' : '#fff', color: li === 0 ? '#fff' : '#111', fontFamily: SANS, fontWeight: 900, fontSize: size,
            padding: '10px 26px', lineHeight: 1.25, transform: `translateX(${(1 - p) * -700}px)`, whiteSpace: 'nowrap'}}>
            {line.map(seg).map((g, gi) => <span key={gi} style={{color: g.hl ? (li === 0 ? th.accent : th.mark) : undefined}}>{g.t}</span>)}
          </div>
        );
      })}
    </div>
  );
};

// ------------------------------------------------------------ sub (bottom subtitle)
const Sub: React.FC<{s: TextSpec; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame();
  const size = s.size ?? 46;
  return (
    <div style={{position: 'absolute', top: s.top ?? 1180, left: 60, right: 60, textAlign: 'center', opacity: interpolate(f, [0, 5], [0, 1], clamp)}}>
      {s.lines.map((line, li) => (
        <div key={li} style={{display: 'inline-block', margin: '4px 0', background: 'rgba(0,0,0,.62)', color: '#fff', fontFamily: SANS, fontWeight: 700, fontSize: size, padding: '8px 20px', borderRadius: 10}}>
          {line.map(seg).map((g, gi) => <span key={gi} style={{color: g.hl ? th.accent : undefined}}>{g.t}</span>)}
        </div>
      ))}
    </div>
  );
};

// ------------------------------------------------------------ stamp (day / stage card for series and "5 stages")
// lines[0]: small header ("DAY", "段階")  lines[1]: big number  lines[2] (optional): caption under the card (time etc.)
const Stamp: React.FC<{s: TextSpec; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const size = s.size ?? 150;
  const p = spring({frame: f - 2, fps, config: {damping: 11, stiffness: 170, mass: .7}});
  const [head, num, cap] = s.lines.map((l) => l.map(seg));
  return (
    <div style={{position: 'absolute', top: s.top ?? 330, left: 70, right: 70, display: 'flex', flexDirection: 'column',
      alignItems: s.align === 'center' ? 'center' : 'flex-start', gap: 18, fontFamily: SANS, fontWeight: 900}}>
      <div style={{background: '#fff', borderRadius: 30, overflow: 'hidden', minWidth: size * 1.8, textAlign: 'center', boxShadow: '0 16px 44px rgba(0,0,0,.4)',
        transformOrigin: 'top center', transform: `perspective(900px) rotateX(${(1 - p) * -80}deg)`, opacity: Math.min(1, p * 2)}}>
        <div style={{background: th.mark, color: '#fff', fontSize: size * .3, padding: '8px 30px', letterSpacing: 4}}>{head?.map((g) => g.t).join('')}</div>
        <div style={{color: '#141414', fontSize: size, lineHeight: 1.15, padding: '0 34px 8px'}}>{num?.map((g) => g.t).join('')}</div>
      </div>
      {cap && <div style={{background: 'rgba(0,0,0,.66)', color: '#fff', fontSize: size * .3, padding: '8px 22px', borderRadius: 12, whiteSpace: 'nowrap',
        opacity: interpolate(f, [8, 14], [0, 1], clamp)}}>{cap.map((g, i) => <span key={i} style={{color: g.hl ? th.accent : undefined}}>{g.t}</span>)}</div>}
    </div>
  );
};

export const Text: React.FC<{s: TextSpec; th: Theme; hand: string}> = ({s, th, hand}) => {
  switch (s.style) {
    case 'type': return <Type s={s} th={th} />;
    case 'hand': return <Hand s={s} th={th} font={hand} />;
    case 'label': return <Label s={s} th={th} />;
    case 'sub': return <Sub s={s} th={th} />;
    case 'stamp': return <Stamp s={s} th={th} />;
    default: return <Pop s={s} th={th} />;
  }
};
