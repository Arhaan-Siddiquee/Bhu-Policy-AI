import { useState, type PointerEvent } from 'react';
import {
  ArrowDown, ArrowLeft, ArrowRight, ArrowDownRight, FileText, Map, Plus, SlidersHorizontal, Sparkles,
} from 'lucide-react';

const tools = [
  {
    name: 'GeoInsights GIS', icon: Map, label: '22 selected states', x: 70, y: 40,
    detail: 'Compare drone surveys and property card coverage across states on an interactive map.',
  },
  {
    name: 'AI Research', icon: Sparkles, label: 'Source citations', x: 28, y: 45,
    detail: 'Ask about a policy document and follow the answer back to the passage it came from.',
  },
  {
    name: 'Policy Simulator', icon: SlidersHorizontal, label: 'What-if scenarios', x: 50, y: 65,
    detail: 'Adjust a growth assumption and see how it changes a coverage target over time.',
  },
];

interface ShowcaseProps {
  active: number;
  select: (index: number) => void;
}

function tilt(event: PointerEvent<HTMLDivElement>) {
  if (event.pointerType !== 'mouse') return;
  const { currentTarget, clientX, clientY } = event;
  const rect = currentTarget.getBoundingClientRect();
  const x = (clientX - rect.left) / rect.width - 0.5;
  const y = (clientY - rect.top) / rect.height - 0.5;
  currentTarget.style.setProperty('--tilt', `rotateX(${-y * 10}deg) rotateY(${x * 14}deg)`);
}

export function Terrain({ active, select }: ShowcaseProps) {
  return (
    <>
      <div className="scene" onPointerMove={tilt}
        onPointerLeave={e => e.currentTarget.style.removeProperty('--tilt')}>
        <div className="island">
          <svg className="strata" viewBox="0 0 900 600" aria-hidden="true">
            {[0, 1, 2].map(i => (
              <path key={i} transform={`translate(0 ${i * 20})`}
                d="M9 312 463 151 894 274 438 598Z" opacity={1 - i * .27} />
            ))}
          </svg>
          <picture>
            <source media="(max-width: 850px)" srcSet="/terrain-small.webp" />
            {/* Native art direction keeps the static export independent of an image server. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img width="1536" height="1024" src="/terrain.webp" fetchPriority="high"
              alt="Illustration of farmland, village homes and a river in a floating slice of terrain" />
          </picture>
        </div>
        <div className="island markers">
          {tools.map(({ icon: Icon, name, x, y, label }, i) => (
            <div key={name} className="marker" style={{ left: x + '%', top: y + '%' }}>
              {active === i ? (
                <a className="callout" href="#platform" aria-label={`Explore ${name}: ${label}`}>
                  <Icon size={21} />
                  <span>{name}<small>{label}</small></span>
                  <ArrowDownRight size={15} />
                </a>
              ) : (
                <button className="spot" aria-label={`Show ${name}`} onClick={() => select(i)}>
                  <Plus size={18} />
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
      <div className="hero-base">
        <a href="#platform"><ArrowDown size={15} /> Scroll to explore</a>
        <div className="terrain-controls" role="group" aria-label="Terrain features">
          <span aria-live="polite"><b>0{active + 1}</b> / 03<span className="sr-only"> {tools[active].name}</span></span>
          <button aria-label="Previous feature" onClick={() => select((active + tools.length - 1) % tools.length)}><ArrowLeft /></button>
          <button aria-label="Next feature" onClick={() => select((active + 1) % tools.length)}><ArrowRight /></button>
        </div>
      </div>
    </>
  );
}

// Four rows from the project's shared SVAMITVA snapshot, 4 August 2026.
const states = [
  ['Madhya Pradesh', 43014, 40731, 43014],
  ['Uttar Pradesh', 90573, 75424, 90573],
  ['Gujarat', 14951, 11624, 14900],
  ['Maharashtra', 37819, 23657, 37729],
] as const;

function Coverage() {
  const [survey, setSurvey] = useState(false);
  return (
    <>
      <div className="metrics">
        <button aria-pressed={!survey} onClick={() => setSurvey(false)}>Property cards</button>
        <button aria-pressed={survey} onClick={() => setSurvey(true)}>Drone surveys</button>
      </div>
      {states.map(([name, total, cards, drones]) => {
        const value = (100 * (survey ? drones : cards) / total).toFixed(1) + '%';
        return (
          <div key={name} className="measure">
            {name}<strong>{value}</strong>
            <div><div style={{ width: value }} /></div>
          </div>
        );
      })}
      <small>Share of notified villages · SVAMITVA · 4 August 2026</small>
    </>
  );
}

function Scenario() {
  const [increment, setIncrement] = useState(4);
  return (
    <>
      <p>What if coverage rises by {increment} percentage points a year?</p>
      <div className="projection">
        {[0, 1, 2, 3, 4].map(i => (
          <div key={i} style={{ height: 60 + increment * i + '%' }}>
            <strong>{60 + increment * i}%</strong> {2026 + i}
          </div>
        ))}
      </div>
      <input type="range" value={increment} min={0} max={10} aria-label="Annual percentage point increase"
        onChange={e => setIncrement(Number(e.target.value))} />
      <small>Illustrative scenario · 60% starting coverage</small>
    </>
  );
}

export function WorkspacePreview({ active, select }: ShowcaseProps) {
  const current = tools[active];
  return (
    <section className="platform" id="platform">
      <div className="frame section-space">
        <div>
          <span className="kicker">Platform</span>
          <h2>Inside the <em>workspace.</em></h2>
          <div className="features">
            {tools.map(({ name, icon: Icon, detail }, i) => (
              <button key={name} aria-pressed={active === i} onClick={() => select(i)} aria-controls="preview">
                <Icon size={21} /><span>{name}<small>{detail}</small></span>
                <ArrowRight size={18} />
              </button>
            ))}
          </div>
        </div>
        <div id="preview">
          <div className="preview-title"><current.icon size={18} /> {current.name}<span>Preview</span></div>
          <div key={active} className="sample">
            {active === 0 && <Coverage />}
            {active === 1 && (
              <>
                <p className="prompt">What is the main objective of SVAMITVA?</p>
                <p>SVAMITVA aims to give rural property owners a Record of Rights for their homes and other property in inhabited village areas.</p>
                <details>
                  <summary><FileText size={16} /> SVAMITVA research brief · Passage 1 <Plus size={16} /></summary>
                  <p>“The main objective of SVAMITVA is to give rural property owners a Record of Rights for their homes and other property in inhabited village areas (abadi).”</p>
                </details>
              </>
            )}
            {active === 2 && <Scenario />}
          </div>
        </div>
      </div>
    </section>
  );
}
