import { useEffect, useRef, useState } from 'react';
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  FileText,
  MoveHorizontal,
  Pause,
  Play,
  Search,
  Sparkles,
  X,
} from 'lucide-react';
import { createScene } from './scene';

// Excerpts from backend/data/svamitva.txt, kept local so the homepage needs no session or API call.
const examples = [
  {
    question: 'What is the goal of SVAMITVA?',
    answer: 'To give rural property owners a Record of Rights.',
    passage: 1,
    excerpt: 'give rural property owners a Record of Rights',
    quote:
      'The main objective of SVAMITVA is to give rural property owners a Record of Rights for their homes and other property in inhabited village areas (abadi).',
  },
  {
    question: 'How are boundaries mapped?',
    answer: 'Drone surveys and reference stations help locate property boundaries.',
    passage: 2,
    excerpt: 'drone surveys and Continuously Operating Reference Stations (CORS)',
    quote:
      'SVAMITVA mapping uses drone surveys and Continuously Operating Reference Stations (CORS) to locate property boundaries. Clearer boundaries can help reduce disputes.',
  },
  {
    question: 'Who distributes property cards?',
    answer: 'States and union territories prepare and distribute the cards.',
    passage: 3,
    excerpt: 'States and union territories handle ground verification',
    quote:
      'Under SVAMITVA, the Ministry of Panchayati Raj funds the Survey of India for drone surveys and map preparation. States and union territories handle ground verification, preparation of property cards and distribution.',
  },
];

export function ResearchDemo() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const source = useRef<HTMLDialogElement>(null);
  const scene = useRef<ReturnType<typeof createScene>>(null);
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [ready, setReady] = useState(false);
  const example = examples[index];

  useEffect(() => {
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const syncMotion = () => setPaused(motion.matches);
    syncMotion();
    motion.addEventListener('change', syncMotion);
    const surface = canvas.current!;
    const init = () => {
      scene.current = createScene(
        surface,
        examples.map((item) => item.excerpt),
        motion.matches,
      );
      setReady(!!scene.current);
    };
    const lost = (event: Event) => {
      event.preventDefault();
      scene.current?.dispose();
      scene.current = null;
      setReady(false);
    };
    init();
    surface.addEventListener('webglcontextlost', lost);
    surface.addEventListener('webglcontextrestored', init);
    return () => {
      scene.current?.dispose();
      motion.removeEventListener('change', syncMotion);
      surface.removeEventListener('webglcontextlost', lost);
      surface.removeEventListener('webglcontextrestored', init);
    };
  }, []);

  useEffect(() => {
    scene.current?.update(index, paused);
  }, [index, paused, ready]);

  return (
    <>
      <div className="research-demo" role="group" aria-label="Interactive research example">
        <canvas
          ref={canvas}
          className="source-model"
          tabIndex={ready ? 0 : -1}
          role="img"
          aria-label="3D policy documents. Drag or press the left and right arrow keys to rotate."
          onKeyDown={(e) => {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
              e.preventDefault();
              scene.current?.rotate(e.key === 'ArrowLeft' ? -0.25 : 0.25);
            }
          }}
        />
        {!ready && (
          <div aria-hidden="true" className="source-fallback">
            <FileText /> SVAMITVA
            <span>{example.answer}</span>
          </div>
        )}
        <div className="question-bubble">
          <Search size={17} />
          <span key={index}>{example.question}</span>
        </div>
        <div className="answer-bubble" aria-live="polite">
          <span>
            <Sparkles size={16} /> BhuPolicy AI
          </span>
          <p key={index}>{example.answer}</p>
          <button onClick={() => source.current?.showModal()}>
            <FileText size={15} /> Source · Passage {example.passage} <ArrowUpRight size={15} />
          </button>
        </div>
        <dialog ref={source} aria-labelledby="source-title" className="source-dialog">
          <form method="dialog">
            <button aria-label="Close source">
              <X size={20} />
            </button>
          </form>
          <span className="kicker">Passage {example.passage}</span>
          <h2 id="source-title">SVAMITVA research brief</h2>
          <blockquote>
            “{example.quote.split(example.excerpt)[0]}
            <mark>{example.excerpt}</mark>
            {example.quote.split(example.excerpt)[1]}”
          </blockquote>
          <p>
            Shared research brief · Based on the Ministry of Panchayati Raj release of 4 August
            2026.
          </p>
        </dialog>
      </div>
      <div className="hero-base">
        <a href="#platform">
          <ArrowDown size={15} /> Scroll to explore
        </a>
        <div className="demo-controls" role="group" aria-label="Research examples">
          {ready && (
            <>
              <span className="drag-hint">
                <MoveHorizontal size={16} /> Drag to rotate
              </span>
              <button
                aria-label={paused ? 'Play animation' : 'Pause animation'}
                onClick={() => setPaused(!paused)}
              >
                {paused ? <Play /> : <Pause />}
              </button>
            </>
          )}
          <span>
            <b>0{index + 1}</b> / 03
          </span>
          <button
            aria-label="Previous example"
            onClick={() => setIndex((index + examples.length - 1) % examples.length)}
          >
            <ArrowLeft />
          </button>
          <button aria-label="Next example" onClick={() => setIndex((index + 1) % examples.length)}>
            <ArrowRight />
          </button>
        </div>
      </div>
    </>
  );
}
