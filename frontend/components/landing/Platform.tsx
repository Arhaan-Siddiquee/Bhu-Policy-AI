import { useState } from 'react';
import {
  ArrowRight,
  BookOpenText,
  ChartNoAxesCombined,
  Map,
  SlidersHorizontal,
} from 'lucide-react';

const tools = [
  {
    name: 'AI Research',
    icon: BookOpenText,
    detail:
      'Search selected documents together. Open numbered citations to read the passages behind an answer.',
    input: 'Policy documents',
    output: 'Cited answers',
  },
  {
    name: 'Data analysis',
    icon: ChartNoAxesCombined,
    detail:
      'Calculate totals, averages and rankings from your tables. Check which column and method produced the result.',
    input: 'Spreadsheets',
    output: 'Calculations',
  },
  {
    name: 'GeoInsights GIS',
    icon: Map,
    detail:
      'Compare survey and property card coverage across 22 selected states. Select a region to inspect its figures.',
    input: 'State indicators',
    output: 'Coverage maps',
  },
  {
    name: 'Policy Simulator',
    icon: SlidersHorizontal,
    detail:
      'Change the baseline, annual growth or time horizon. Compare saved scenarios year by year.',
    input: 'Assumptions',
    output: 'Scenario comparisons',
  },
];

export function Platform() {
  const [active, select] = useState(0);
  const current = tools[active];
  return (
    <section className="platform" id="platform">
      <div className="frame section-space">
        <div>
          <span className="kicker">Platform</span>
          <h2>
            Inside the <em>workspace.</em>
          </h2>
          <div className="features">
            {tools.map(({ name, icon: Icon, detail }, i) => (
              <button
                key={name}
                aria-pressed={active === i}
                onPointerEnter={(event) => {
                  if (event.pointerType === 'mouse') select(i);
                }}
                onFocus={(event) => {
                  if (event.currentTarget.matches(':focus-visible')) select(i);
                }}
                onClick={() => select(i)}
                aria-controls="process"
              >
                <Icon size={21} />
                <span>
                  {name}
                  <span className="feature-detail" aria-hidden={active !== i}>
                    <small>{detail}</small>
                  </span>
                </span>
                <ArrowRight size={18} />
              </button>
            ))}
          </div>
        </div>
        <div id="process" aria-live="polite">
          <div className="process-art" key={active}>
            <svg viewBox="0 0 560 340" fill="none" aria-hidden="true">
              {Array.from({ length: 45 }, (_, i) => {
                const t = i / 44;
                const y = 36 + t * 268;
                const paths = [
                  `M0 ${y} C175 ${-150 + 620 * t} 182 170 280 170 S385 170 560 170`,
                  `M0 ${y} Q125 ${y} 280 170 L375 ${255 - 150 * t} 465 ${220 - 80 * t} 560 ${100 - 80 * t}`,
                  `M0 ${y} C120 ${y - 200} 166 ${y + 100} 280 170 S420 ${y - 120} 560 ${y}`,
                  `M0 170 Q140 170 280 170 C430 170 445 ${y} 560 ${y}`,
                ];
                return (
                  <g key={i}>
                    <path d={paths[active]} stroke="currentColor" opacity={0.15 + t * 0.65} />
                    {i % 6 === 2 && (
                      <path
                        className="flow-pulse"
                        d={paths[active]}
                        pathLength="100"
                        style={{ animationDelay: `-${(i * 0.31) % 3}s` }}
                      />
                    )}
                  </g>
                );
              })}
            </svg>
            <current.icon className="process-icon" strokeWidth={1.3} />
            <div>
              {current.input}
              <ArrowRight size={16} />
              {current.output}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
