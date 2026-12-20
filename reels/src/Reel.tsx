// Data-driven reel. All content comes from a JSON file passed with --props (see reels/STYLE.md).
import React, {useEffect, useState} from 'react';
import {
  AbsoluteFill, Audio, Easing, OffthreadVideo, Sequence, continueRender, delayRender,
  interpolate, spring, staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import {HANDS, SANS, Seg, Text, TextSpec, Theme, typeFrames} from './text';

export const FPS = 30;
type Clip = {src: string; from?: number; label?: string; x?: number};
export type Scene = {
  type: 'clip' | 'split' | 'table' | 'list';
  dur: number;                       // seconds
  src?: string; from?: number;       // clip: file under public/, start offset in seconds
  zoom?: number;                     // clip: slow zoom amount (0.08 default, negative = zoom out)
  dim?: number;                      // 0..1 darken the clip
  blur?: number;                     // px
  texts?: TextSpec[];
  cta?: 'save' | 'follow' | 'comment';
  sfx?: string; sfxVol?: number;     // file under public/sfx
  cut?: 'punch' | 'flash' | 'whip' | 'none';   // how this scene starts
  top?: Clip; bottom?: Clip; badge?: string;    // split
  bg?: string; title?: Seg[]; cols?: [string, string]; rows?: [string, string, string][]; note?: string; // table
  items?: Seg[][];                                // list (shown top to bottom, numbered)
};
export type ReelProps = {
  scenes: Scene[];
  bgm?: string; bgmVol?: number;
  series?: {text: string; tag?: string};
  progress?: boolean;
  theme?: Partial<Theme>;
  hand?: 'klee' | 'yomogi' | 'kurenaido';
};

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const fr = (s: number) => Math.round(s * FPS);
export const totalFrames = (p: ReelProps) => p.scenes.reduce((a, s) => a + fr(s.dur), 0);

const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const list: [string, string][] = [[SANS, 'NotoSansJP.ttf'], ['KLEE', 'KleeOne-SemiBold.ttf'], ['YOMOGI', 'Yomogi-Regular.ttf'], ['KURE', 'ZenKurenaido-Regular.ttf']];
    Promise.all(list.map(([n, file]) => new FontFace(n, `url(${staticFile('fonts/' + file)})`, n === SANS ? {weight: '100 900'} : {}).load()
      .then((ff) => (document.fonts as any).add(ff)))).then(() => continueRender(h));
  }, [h]);
};

const Video: React.FC<{c: Clip; dur: number; zoom?: number; cut?: string; style?: React.CSSProperties}> = ({c, dur, zoom = .08, cut = 'punch', style}) => {
  const f = useCurrentFrame();
  const punch = cut === 'punch' ? interpolate(f, [0, 5], [1.12, 1], {...clamp, easing: Easing.out(Easing.cubic)}) : 1;
  const whip = cut === 'whip' ? interpolate(f, [0, 6], [-260, 0], {...clamp, easing: Easing.out(Easing.cubic)}) : 0;
  const z = zoom >= 0 ? 1 + zoom * f / fr(dur) : 1 - zoom * (1 - f / fr(dur));
  return (
    <OffthreadVideo src={staticFile(c.src)} startFrom={fr(c.from ?? 0)} muted
      style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: `${(c.x ?? .5) * 100}% 50%`,
        transform: `translateX(${whip}px) scale(${z * punch})`, filter: cut === 'whip' && f < 6 ? `blur(${(6 - f) * 3}px)` : undefined, ...style}} />
  );
};

const Flash: React.FC = () => {
  const f = useCurrentFrame();
  return <AbsoluteFill style={{background: '#fff', opacity: interpolate(f, [0, 7], [.85, 0], clamp)}} />;
};

const Cta: React.FC<{kind: string; th: Theme}> = ({kind, th}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const p = spring({frame: f - 12, fps, config: {damping: 6, stiffness: 160}});
  const bob = Math.sin(f / 4) * 6 * Math.min(1, Math.max(0, (f - 22) / 10));
  const icon = kind === 'save' ? <path d="M6 3h12v18l-6-4-6 4z" fill={th.accent} stroke="#000" strokeWidth="1.4" strokeLinejoin="round" />
    : kind === 'comment' ? <path d="M4 5h16v11H9l-5 4z" fill={th.accent} stroke="#000" strokeWidth="1.4" strokeLinejoin="round" />
    : <g><circle cx="12" cy="12" r="9" fill={th.accent} stroke="#000" strokeWidth="1.4" /><path d="M12 8v8M8 12h8" stroke="#000" strokeWidth="2" strokeLinecap="round" /></g>;
  return (
    <div style={{position: 'absolute', top: 840, left: 0, right: 0, display: 'flex', justifyContent: 'center', transform: `translateY(${bob}px) scale(${p})`}}>
      <svg width="150" height="150" viewBox="0 0 24 24">{icon}</svg>
    </div>
  );
};

const Split: React.FC<{s: Scene; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const a = spring({frame: f, fps, config: {damping: 14}});
  const b = spring({frame: f - 4, fps, config: {damping: 14}});
  const v = spring({frame: f - 10, fps, config: {damping: 7, stiffness: 200}});
  const lab = (c: string, p: number): React.CSSProperties => ({position: 'absolute', left: 40, fontFamily: SANS, fontWeight: 900, fontSize: 58, color: c,
    WebkitTextStroke: '12px #000', paintOrder: 'stroke fill', transform: `translateX(${(1 - p) * -400}px)`, whiteSpace: 'nowrap'});
  const half = (c: Clip, p: number, dir: number, isTop: boolean) => (
    <div style={{position: 'absolute', [isTop ? 'top' : 'bottom']: 0, left: 0, right: 0, height: 955, overflow: 'hidden', transform: `translateX(${(1 - p) * 1080 * dir}px)`}}>
      <OffthreadVideo src={staticFile(c.src)} startFrom={fr(c.from ?? 0)} muted style={{width: 1080, height: 1920, objectFit: 'cover', marginTop: -480}} />
      {c.label && <div style={{...lab(isTop ? '#fff' : th.accent, p), [isTop ? 'bottom' : 'top']: 40}}>{c.label}</div>}
    </div>
  );
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {half(s.top!, a, -1, true)}
      {half(s.bottom!, b, 1, false)}
      <div style={{position: 'absolute', top: 850, left: 430, width: 220, height: 220, borderRadius: 110, background: th.mark, border: '8px solid #fff',
        display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${v}) rotate(${(1 - v) * -90}deg)`}}>
        <span style={{fontFamily: SANS, fontWeight: 900, fontSize: (s.badge ?? 'VS').length > 2 ? 64 : 100, color: '#fff', fontStyle: 'italic'}}>{s.badge ?? 'VS'}</span>
      </div>
    </AbsoluteFill>
  );
};

const segs = (t: Seg[] | undefined, th: Theme) => (t ?? []).map((g, i) => typeof g === 'string' ? <span key={i}>{g}</span> : <span key={i} style={{color: g.hl ? th.accent : undefined}}>{g.t}</span>);

export const rowAt = (i: number) => 22 + i * 14;
const Table: React.FC<{s: Scene; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const t = spring({frame: f - 2, fps, config: {damping: 13}});
  const box = spring({frame: f - 10, fps, config: {damping: 15}});
  const good = (v: string) => v === '◎';
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 330, left: 0, right: 0, textAlign: 'center', fontFamily: SANS, fontWeight: 900, fontSize: 88, color: '#fff',
        WebkitTextStroke: '16px #000', paintOrder: 'stroke fill', transform: `scale(${.5 + .5 * t})`, opacity: t}}>{segs(s.title, th)}</div>
      <div style={{position: 'absolute', top: 540, left: 80, right: 80, background: 'rgba(255,255,255,.96)', borderRadius: 40, padding: '20px 30px',
        transform: `translateY(${(1 - box) * 200}px)`, opacity: box, fontFamily: SANS, fontWeight: 900, boxShadow: '0 20px 60px rgba(0,0,0,.5)'}}>
        <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', textAlign: 'center', fontSize: 38, padding: '18px 0', lineHeight: 1.2}}>
          <div /><div style={{color: '#777', whiteSpace: 'pre-line'}}>{s.cols?.[0]}</div><div style={{color: th.mark, whiteSpace: 'pre-line'}}>{s.cols?.[1]}</div>
        </div>
        {(s.rows ?? []).map((r, i) => {
          const p = spring({frame: f - rowAt(i), fps, config: {damping: 12, stiffness: 160}});
          const st = spring({frame: f - rowAt(i) - 5, fps, config: {damping: 6, stiffness: 220}});
          return (
            <div key={i} style={{display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', textAlign: 'center', alignItems: 'center', height: 130,
              borderTop: '3px solid #e6e6e6', transform: `translateX(${(1 - p) * 120}px)`, opacity: p}}>
              <div style={{fontSize: 40, color: '#222'}}>{r[0]}</div>
              {[r[1], r[2]].map((v, k) => (
                <div key={k} style={{position: 'relative', fontSize: v.length > 1 ? 40 : 60, color: good(v) ? th.mark : '#444'}}>
                  {k === 1 && good(v) && <div style={{position: 'absolute', left: '50%', top: '50%', width: 116, height: 116, margin: '-58px 0 0 -58px', borderRadius: 58, background: th.accent, transform: `scale(${st})`}} />}
                  <span style={{position: 'relative'}}>{v}</span>
                </div>
              ))}
            </div>
          );
        })}
      </div>
      {s.note && <div style={{position: 'absolute', top: 1250, left: 40, right: 40, textAlign: 'center', fontFamily: SANS, fontWeight: 700, fontSize: 32, color: '#fff',
        WebkitTextStroke: '8px #000', paintOrder: 'stroke fill', opacity: interpolate(f, [rowAt((s.rows ?? []).length), rowAt((s.rows ?? []).length) + 10], [0, 1], clamp)}}>{s.note}</div>}
    </AbsoluteFill>
  );
};

const List: React.FC<{s: Scene; th: Theme}> = ({s, th}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const t = spring({frame: f - 2, fps, config: {damping: 13}});
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: 330, left: 0, right: 0, textAlign: 'center', fontFamily: SANS, fontWeight: 900, fontSize: 84, color: '#fff',
        WebkitTextStroke: '16px #000', paintOrder: 'stroke fill', transform: `scale(${.5 + .5 * t})`, opacity: t}}>{segs(s.title, th)}</div>
      <div style={{position: 'absolute', top: 560, left: 70, right: 70, display: 'flex', flexDirection: 'column', gap: 26}}>
        {(s.items ?? []).map((it, i) => {
          const p = spring({frame: f - 16 - i * 14, fps, config: {damping: 13, stiffness: 170}});
          return (
            <div key={i} style={{display: 'flex', alignItems: 'center', gap: 26, background: 'rgba(255,255,255,.95)', borderRadius: 26, padding: '26px 30px',
              transform: `translateX(${(1 - p) * 900}px)`, fontFamily: SANS, fontWeight: 900, fontSize: 50, color: '#1d1d1f'}}>
              <span style={{flex: 'none', width: 84, height: 84, borderRadius: 42, background: i === 0 ? th.mark : '#1d1d1f', color: '#fff',
                display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 46}}>{i + 1}</span>
              <span style={{whiteSpace: 'nowrap'}}>{it.map((g, k) => typeof g === 'string' ? <span key={k}>{g}</span> : <span key={k} style={{color: g.hl ? th.mark : undefined}}>{g.t}</span>)}</span>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const Series: React.FC<{p: ReelProps; th: Theme; total: number}> = ({p, th, total}) => {
  const f = useCurrentFrame();
  return (
    <>
      {p.progress !== false && <div style={{position: 'absolute', top: 0, left: 0, height: 10, width: `${(f / total) * 100}%`, background: th.accent}} />}
      {p.series && <div style={{position: 'absolute', top: 250, left: 0, right: 0, textAlign: 'center'}}>
        <span style={{fontFamily: SANS, fontWeight: 900, fontSize: 36, background: '#fff', color: '#111', padding: '8px 26px', borderRadius: 40}}>
          {p.series.text}{p.series.tag && <span style={{color: th.mark}}> {p.series.tag}</span>}
        </span>
      </div>}
    </>
  );
};

export const Reel: React.FC<ReelProps> = (p) => {
  useFonts();
  const th: Theme = {accent: p.theme?.accent ?? '#FFE400', mark: p.theme?.mark ?? '#FF3B30'};
  const hand = HANDS[p.hand ?? 'klee'];
  const total = totalFrames(p);
  let at = 0;
  const seq = p.scenes.map((s) => { const st = at; at += fr(s.dur); return {s, st, d: fr(s.dur)}; });
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {seq.map(({s, st, d}, i) => (
        <Sequence key={i} from={st} durationInFrames={d}>
          <AbsoluteFill style={{overflow: 'hidden'}}>
            {s.type === 'split' ? <Split s={s} th={th} /> : (
              <>
                {(s.src || s.bg) && <AbsoluteFill style={{filter: `${s.blur ?? (s.type !== 'clip' ? 14 : 0) ? `blur(${s.blur ?? 14}px)` : ''} brightness(${1 - (s.dim ?? (s.type !== 'clip' ? .45 : 0))})`}}>
                  <Video c={{src: (s.src ?? s.bg)!, from: s.from}} dur={s.dur} zoom={s.zoom ?? (s.type === 'clip' ? .08 : .04)} cut={s.cut ?? 'punch'} />
                </AbsoluteFill>}
                {s.type === 'clip' && <AbsoluteFill style={{background: 'linear-gradient(rgba(0,0,0,.42),rgba(0,0,0,0) 45%)'}} />}
                {s.type === 'table' && <Table s={s} th={th} />}
                {s.type === 'list' && <List s={s} th={th} />}
              </>
            )}
            {(s.texts ?? []).map((t, k) => (
              <Sequence key={k} from={fr(t.at ?? 0)} durationInFrames={d - fr(t.at ?? 0)} layout="none"><Text s={t} th={th} hand={hand} /></Sequence>
            ))}
            {s.cta && <Cta kind={s.cta} th={th} />}
            {s.cut === 'flash' && <Flash />}
          </AbsoluteFill>
        </Sequence>
      ))}
      <Series p={p} th={th} total={total} />
      {p.bgm && <Audio src={staticFile('bgm/' + p.bgm)} volume={(f) => interpolate(f, [0, 10, total - 30, total], [.3, p.bgmVol ?? .5, p.bgmVol ?? .5, 0], clamp)} />}
      {seq.map(({s, st, d}, i) => (
        <React.Fragment key={'a' + i}>
          {s.sfx && <Sequence from={st} durationInFrames={d}><Audio src={staticFile('sfx/' + s.sfx)} volume={s.sfxVol ?? .35} /></Sequence>}
          {i > 0 && s.cut !== 'none' && <Sequence from={Math.max(0, st - 4)} durationInFrames={30}><Audio src={staticFile('sfx/whoosh.mp3')} volume={.3} /></Sequence>}
          {(s.texts ?? []).filter((t) => t.style === 'type').map((t, k) => (
            <Sequence key={k} from={st + fr(t.at ?? 0) + 4} durationInFrames={Math.max(8, typeFrames(t) - 6)}><Audio src={staticFile('sfx/typing_laptop.mp3')} volume={.45} /></Sequence>
          ))}
          {s.type === 'table' && (s.rows ?? []).map((_, k) => <Sequence key={k} from={st + rowAt(k)} durationInFrames={20}><Audio src={staticFile('sfx/pop.mp3')} volume={.55} /></Sequence>)}
          {s.type === 'list' && (s.items ?? []).map((_, k) => <Sequence key={k} from={st + 16 + k * 14} durationInFrames={20}><Audio src={staticFile('sfx/pop.mp3')} volume={.5} /></Sequence>)}
          {s.type === 'split' && <Sequence from={st + 10} durationInFrames={30}><Audio src={staticFile('sfx/pop_long.mp3')} volume={.55} /></Sequence>}
        </React.Fragment>
      ))}
    </AbsoluteFill>
  );
};
