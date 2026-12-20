'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { ArrowDown, ArrowUpRight, Menu, Plus, Sparkles, X } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { Brand } from '@/components/layout/Brand';
import { Terrain, WorkspacePreview } from '@/components/landing/Platform';
import './landing.css';

const steps = [
  ['Choose your sources', 'Start with the shared SVAMITVA brief and dataset, or upload your own reports and spreadsheets.'],
  ['Ask a question', 'Select the files you want to search. Check the cited passages or review how a calculation was made.'],
  ['Compare outcomes', 'Explore coverage on the state map, then change the assumptions in a scenario and compare the results.'],
];

const questions = [
  ['Where does the sample data come from?', 'The SVAMITVA research brief and table draw on a Ministry of Panchayati Raj release dated 4 August 2026. The table covers 22 selected states and is a snapshot. Its totals do not represent all of India.'],
  ['Can I use my own documents?', 'Yes. Upload non-sensitive research material such as text-based PDFs, Word documents, CSV files and Excel workbooks. You can organise them into workspaces and choose which sources to query.'],
  ['How do I check an AI answer?', 'Open the numbered citations to read the source passages. For data questions, check the selected column and calculation method. Always verify the original evidence before drawing conclusions.'],
  ['Are the simulations official forecasts?', 'No. BhuPolicy AI is an academic research prototype. Its projections illustrate your assumptions and its maps are for reference only.'],
];

function Navigation() {
  const [open, setOpen] = useState(false);
  return (
    <header className="site-nav frame" onKeyDown={e => { if (e.key === 'Escape') setOpen(false); }}>
      <Brand />
      <nav id="site-links" aria-label="Main" data-open={open} onClick={() => setOpen(false)}>
        <a href="#platform">Platform</a>
        <a href="#how">How it works</a>
        <a href="#faq">FAQs</a>
      </nav>
      <div className="account-links">
        <Link href="/login">Log in</Link>
        <Link className="pill" href="/register">Get started <ArrowUpRight /></Link>
        <button aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open}
          aria-controls="site-links" onClick={() => setOpen(!open)}>
          {open ? <X /> : <Menu />}
        </button>
      </div>
    </header>
  );
}

export default function RootPage() {
  const { isAuthenticated, loading } = useAuth();
  const router = useRouter();
  const [tool, setTool] = useState(0);

  useEffect(() => {
    if (!loading && isAuthenticated) router.replace('/overview');
  }, [isAuthenticated, loading, router]);

  return (
    <div className="landing">
      <div className="sky" id="top">
        <Navigation />
        <section className="hero frame" aria-labelledby="headline">
          <div className="intro">
            <div className="signal"><Sparkles size={15} /> AI-powered land research</div>
            <h1 id="headline">Land policy,<br /><em>made clear.</em></h1>
            <p>Ask questions about land policy, map coverage across Indian states, and test scenarios in one research workspace.</p>
            <div className="actions">
              <Link className="pill lime" href="/register">Start researching <ArrowUpRight /></Link>
              <a className="pill glass" href="#platform">Explore platform <ArrowDown /></a>
            </div>
          </div>
          <Terrain active={tool} select={setTool} />
        </section>
      </div>

      <main>
        <WorkspacePreview active={tool} select={setTool} />
        <section id="how" className="paper">
          <div className="frame section-space">
            <span className="kicker">How it works</span>
            <h2>From source to <em>scenario.</em></h2>
            <ol>
              {steps.map(([title, text], index) => (
                <li key={title}>
                  <span>0{index + 1}</span>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>
        <section id="faq" className="frame section-space faq">
          <div>
            <span className="kicker">FAQs</span>
            <h2>Common <em>questions.</em></h2>
          </div>
          <div>
            {questions.map(([question, answer]) => (
              <details key={question}>
                <summary>{question}<Plus size={20} /></summary>
                <p>{answer}</p>
              </details>
            ))}
          </div>
        </section>
        <section className="closing">
          <h2>Bring your first <em>question.</em></h2>
          <Link className="pill lime" href="/register">Get started <ArrowUpRight /></Link>
        </section>
      </main>
      <footer className="frame">
        <Brand />
        <span>Academic research prototype</span>
        <a href="#top">Back to top ↑</a>
      </footer>
    </div>
  );
}
