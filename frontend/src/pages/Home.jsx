import React from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ArrowUpRight, Braces, Clock3, Database, GitBranch, Layers3, ShieldCheck, TerminalSquare } from 'lucide-react'
import { Botanical } from '../components/Brand.jsx'

const features = [
  {num:'01', icon:Braces,title:'A language of its own',desc:'FlowScript turns readable, step-based definitions into work that the interpreter can understand.'},
  {num:'02', icon:Clock3,title:'Execution that keeps going',desc:'FastAPI submits executions to a Celery worker, with durable status and error classification.'},
  {num:'03', icon:GitBranch,title:'Every step tells a story',desc:'Structured logs and step-by-step traces make runs inspectable, including attempts and timing.'},
]
function WorkflowArt() {
  return (
    <svg
      className="hero-workflow-art"
      viewBox="0 0 420 170"
      fill="none"
      aria-hidden="true"
    >
      {/* Golden workflow connections */}
      <g stroke="#B49A65" strokeWidth="1.5">
        <path d="M87 85 H183" />
        <path d="M237 85 H260 C300 85 280 40 335 40" />
        <path d="M260 85 C300 85 280 130 335 130" />

        
      </g>

      {/* Workflow cards */}
      {[[60, 85], [210, 85], [362, 40], [362, 130]].map(
        ([x, y], i) => (
          <rect
            key={i}
            x={x - 27}
            y={y - 27}
            width="54"
            height="54"
            rx="12"
            fill="#FAF7F2"
            stroke="#B49A65"
          />
        )
      )}

      {/* Start execution */}
      <path
        d="M53 73 L72 85 L53 97 Z"
        fill="#653747"
      />

      {/* Processing engine */}
      <g stroke="#653747" strokeWidth="2">
        <circle cx="210" cy="85" r="11" />
        <circle cx="210" cy="85" r="4" />

        {Array.from({ length: 8 }, (_, i) => (
          <path
            key={i}
            d="M210 69 V74"
            transform={`rotate(${i * 45} 210 85)`}
          />
        ))}

        {/* Database */}
        <ellipse cx="362" cy="32" rx="12" ry="5" />
        <path d="M350 32 V48 C350 55 374 55 374 48 V32" />
        <path d="M350 40 C350 47 374 47 374 40" />

        {/* Code */}
        <path d="M353 122 L345 130 L353 138" />
        <path d="M371 122 L379 130 L371 138" />
        <path d="M365 119 L359 141" />
      </g>

      {/* Connection nodes */}
      <circle cx="135" cy="85" r="3" fill="#BD8797" />
      <circle cx="260" cy="85" r="3" fill="#B49A65" />

      {/* Champagne-gold sparkles */}
      
      <circle cx="110" cy="28" r="2" fill="#B49A65" />
      <circle cx="310" cy="110" r="2" fill="#B49A65" />
      <circle cx="175" cy="135" r="2" fill="#BD8797" />
    </svg>
  )
}
function SampleEditor(){return <div className="hero-editor">
  <div className="hero-editor-top"><span className="editor-dots"><i/><i/><i/></span><span>hello.flow</span><span className="hero-editor-tag">FLOWSCRIPT</span></div>
  <div className="sample-code" aria-label="Illustrative FlowScript example">
    <div><span>01</span><code><b>flow</b> little_moments {'{'}</code></div>
    <div><span>02</span><code>    <b>step</b> <em>"Begin"</em> {'{'}</code></div>
    <div><span>03</span><code>        <b>let</b> hello = <em>"world"</em></code></div>
    <div><span>04</span><code>        <strong>print</strong>(hello)</code></div>
    <div><span>05</span><code>    {'}'}</code></div>
    <div><span>06</span><code>{'}'}</code></div>
  </div>
  <div className="hero-result"><span className="small-circle"/><span>Illustrative example · inspect real output in the playground</span></div>
</div>}

export default function Home(){return <>
  <section className="hero-section">

  

  <div className="page-container hero-grid">
    <div className="hero-copy"><div className="mini-rule"><span className="mini-rule-line"/> A DIFFERENT KIND OF DEVELOPER TOOL</div>
      <h1>Complex workflows.<br/><em>Simple by design.</em></h1>
      <p className="hero-lead">An expressive little language. A robust execution engine. A home for the curious things that happen <i>after</i> you hit run.</p>
      <div className="hero-actions"><Link to="/playground" className="button primary">Explore the playground <ArrowUpRight size={17}/></Link><Link to="/docs" className="text-link">Get to know FlowScript <ArrowRight size={17}/></Link></div>
      <div className="hero-aside"><span className="cross-mark">✳</span><span>Built with intention.<br/>Engineered for understanding.</span></div>
    </div>
    <div className="hero-art"><div className="hero-pink-wash"/><WorkflowArt/><span className="vertical-note">A SMALL LANGUAGE FOR BIG IDEAS — EST. 2026</span><SampleEditor/><div className="hand-note">the magic is in<br/>the details <svg viewBox="0 0 80 30" width="80" height="30"><path d="M4 3C28 5 24 30 68 22m0 0-10-6m10 6-9 7" fill="none" stroke="currentColor" strokeWidth="1.3"/></svg></div></div>
  </div><div className="hero-bottom-border"/></section>
  <section className="intro-section page-container"><div className="section-side-note"><span>01 / THE IDEA</span><span className="side-line"/></div><div className="intro-content"><p className="eyebrow rose">MEET TASKKERNEL</p><h2>More than a script.<br/><em>A system behind it.</em></h2><p>TaskKernel is a backend workflow execution engine powered by a custom language, FlowScript. Write a workflow, submit it for asynchronous execution, and follow what happens through structured logs and traces.</p><Link to="/about" className="text-link wine">The story behind the system <ArrowRight size={16}/></Link></div><div className="intro-quote"><span>“</span><p>What really happens between writing code and watching it run?</p><div className="quote-rule"/></div></section>
  <section className="features-section"><div className="page-container"><div className="section-header"><div><p className="eyebrow rose">THE THOUGHTFUL DETAILS</p><h2>Built to make things <em>make sense.</em></h2></div><p>From the first token to the final trace, every layer has a purpose.</p></div><div className="feature-grid">{features.map(f=><article className="feature-card" key={f.num}><div className="feature-top"><span>{f.num} / THE ENGINE</span><f.icon size={22} strokeWidth={1.3}/></div><h3>{f.title}</h3><p>{f.desc}</p><div className="feature-bottom"><span className="line-decoration"/><ArrowUpRight size={18}/></div></article>)}</div></div></section>
  <section className="flow-diagram-section page-container"><div className="diagram-copy"><p className="eyebrow rose">A PEEK BEHIND THE CURTAIN</p><h2>From an idea<br/>to an <em>execution.</em></h2><p>The API, interpreter, worker, and database each have a role. Together they turn simple FlowScript into something you can observe and understand.</p><Link to="/docs" className="button outline">Explore the documentation <ArrowRight size={16}/></Link></div><div className="pipeline" aria-label="Workflow execution architecture"><div className="pipeline-node"><TerminalSquare size={23}/><strong>FlowScript</strong><span>Source</span></div><span className="pipe-connect">→</span><div className="pipeline-node"><Braces size={23}/><strong>Interpreter</strong><span>Parse & evaluate</span></div><span className="pipe-connect">→</span><div className="pipeline-node"><Layers3 size={23}/><strong>Worker</strong><span>Celery + Redis</span></div><span className="pipe-connect">→</span><div className="pipeline-node"><Database size={23}/><strong>Trace</strong><span>PostgreSQL</span></div><span className="diagram-footnote">Built with FastAPI · Python · Redis · Celery · PostgreSQL</span></div></section>
  <section className="cta-section"><Botanical className="cta-botanical"/><div className="page-container cta-inner"><p className="eyebrow">A WORKFLOW STARTS WITH ONE LINE</p><h2>Go on. <em>Make something flow.</em></h2><p>Explore a real interpreter, with a little room for experimentation.</p><Link to="/playground" className="button light">Open the playground <ArrowUpRight size={17}/></Link><span className="cta-foot">Public demo · Restricted, allowlisted built-ins</span></div></section>
</>}
