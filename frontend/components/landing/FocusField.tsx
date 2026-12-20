import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { ArrowDown, BookOpen, Files, FileText, Pause, Play, Quote } from 'lucide-react';
import { createScene } from './scene';

const sources = [
  { name: 'Policy briefs', icon: FileText, x: 35, y: 24 },
  { name: 'Reports', icon: Files, x: 28, y: 50 },
  { name: 'Guidelines', icon: BookOpen, x: 35, y: 76 },
];

function SourceFlow() {
  return (
    <div className="source-flow">
      <svg viewBox="0 0 100 100" fill="none">
        {sources.map(({ name, x, y }, i) => {
          const path = `M${x} ${y} C48 ${y} 50 50 78 50`;
          return (
            <g key={name}>
              <path d={path} pathLength="100" className="source-track" />
              <path d={path} pathLength="100" className="flow-pulse" style={{ animationDelay: `-${i * .8}s` }} />
              <circle cx={x} cy={y} r=".6" fill="currentColor" />
            </g>
          );
        })}
      </svg>
      {sources.map(({ name, icon: Icon, x, y }) => (
        <span className="source-tag" key={name} style={{ left: x + '%', top: y + '%' }}>
          <Icon />{name}
        </span>
      ))}
      <span className="matching">Matching passages</span>
      <span className="answer-tag"><Quote />One cited answer</span>
    </div>
  );
}

export function FocusField() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const renderer = useRef<ReturnType<typeof createScene>>(null);
  const [focus, setFocus] = useState(72);
  const [paused, setPaused] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const syncMotion = () => setPaused(motion.matches);
    syncMotion();
    motion.addEventListener('change', syncMotion);
    const surface = canvas.current!;
    const init = () => {
      renderer.current = createScene(surface);
      setReady(!!renderer.current);
    };
    const lost = (event: Event) => {
      event.preventDefault();
      renderer.current?.dispose();
      renderer.current = null;
      setReady(false);
    };
    init();
    surface.addEventListener('webglcontextlost', lost);
    surface.addEventListener('webglcontextrestored', init);
    return () => {
      renderer.current?.dispose();
      motion.removeEventListener('change', syncMotion);
      surface.removeEventListener('webglcontextlost', lost);
      surface.removeEventListener('webglcontextrestored', init);
    };
  }, []);

  useEffect(() => {
    renderer.current?.update(focus / 100, paused);
  }, [focus, paused, ready]);

  return (
    <>
      <div className="field" style={{ '--focus': focus / 100 } as CSSProperties}
        role="img" aria-label="BhuPolicy AI finds matching passages in policy briefs, reports and guidelines and brings them together in one cited answer.">
        <div className="lens" data-active={ready} data-paused={paused}>
          <div className="lens-light" />
          <canvas
            ref={canvas}
            className="particles"
            onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
            onPointerMove={(e) => {
              if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
              const rect = e.currentTarget.getBoundingClientRect();
              const t = (e.clientX - rect.left) / rect.width;
              setFocus(Math.max(0, Math.min(100, Math.round((t - 0.1) * 125))));
            }}
          />
          <div className="beam">
            <i />
          </div>
          <SourceFlow />
        </div>
      </div>
      <div className="hero-base">
        <a href="#platform">
          <ArrowDown size={15} /> Scroll to explore
        </a>
        <div className="field-controls" role="group" aria-label="Particle animation">
          <button onClick={() => setFocus(0)}>Scatter</button>
          <input
            type="range"
            aria-label="Focus particles"
            aria-valuetext={focus < 25 ? 'Scattered sources' : focus < 60 ? 'Matching passages' : 'One cited answer'}
            min="0"
            max="100"
            value={focus}
            style={{ '--position': focus + '%' } as CSSProperties}
            onChange={(e) => setFocus(e.currentTarget.valueAsNumber)}
          />
          <button onClick={() => setFocus(100)}>Focus</button>
          {ready && (
            <button
              className="motion"
              aria-label={paused ? 'Play animation' : 'Pause animation'}
              onClick={() => setPaused(!paused)}
            >
              {paused ? <Play size={13} /> : <Pause size={13} />}
            </button>
          )}
        </div>
      </div>
    </>
  );
}
