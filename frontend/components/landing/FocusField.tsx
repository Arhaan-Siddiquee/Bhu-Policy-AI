import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { ArrowDown, Pause, Play } from 'lucide-react';
import { createScene } from './scene';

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
      <div className="field" style={{ '--focus': focus / 100 } as CSSProperties} aria-hidden="true">
        <div className="lens" data-active={ready}>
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
