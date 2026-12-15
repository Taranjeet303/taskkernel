import React, {useState} from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ArrowUpRight, BookOpenText, ChevronRight, ShieldCheck } from 'lucide-react'
import { examples } from '../lib/examples.js'

const sections = ['Getting started','Language essentials','Flow & steps','Tasks & control flow','Available built-ins','Playground limits','API reference']
const snippet = (code)=><pre className="docs-code"><code>{code}</code></pre>
export default function Docs(){const [active,setActive] = useState('Getting started');return <>
 <section className="page-hero docs-hero"><div className="page-container"><div className="mini-rule"><span className="mini-rule-line"/> LANGUAGE REFERENCE</div><h1>A guide to <em>FlowScript.</em></h1><p>The essentials, from your very first flow to understanding an execution trace.</p></div></section>
 <div className="page-container docs-layout"><aside className="docs-sidebar"><p className="eyebrow">ON THIS PAGE</p>{sections.map(s=><a href={`#${s.toLowerCase().replace(/[^a-z]+/g,'-')}`} onClick={()=>setActive(s)} key={s} className={active===s?'selected':''}>{s}<ChevronRight size={14}/></a>)}<div className="docs-sidebox"><BookOpenText size={19}/><p>Ready to experiment?</p><Link to="/playground">Open playground <ArrowRight size={13}/></Link></div></aside>
 <article className="docs-content">
 <section id="getting-started"><p className="eyebrow rose">01 / FIRST STEPS</p><h2>Getting started</h2><p>FlowScript is the small, purpose-built language behind TaskKernel. A program starts with a <code>flow</code> definition and contains named <code>step</code> blocks. Each statement ends with a newline, not a semicolon.</p>{snippet(examples[0].code)}<p>In the playground, write your source, press <strong>Run workflow</strong>, and inspect the result. Runs are asynchronous, so the interface polls for their status.</p></section>
 <section id="language-essentials"><p className="eyebrow rose">02 / FOUNDATIONS</p><h2>Language essentials</h2><p>Declare variables with <code>let</code>, use <code>#</code> for single-line comments, and work with numbers, strings, booleans, lists and records. Optional type annotations include <code>Number</code>, <code>String</code>, <code>Boolean</code>, <code>List</code>, and <code>Record</code>.</p>{snippet(`let name: String = "Ada"
let count = 3
let enabled = true
let values = [1, 2, 3]
# Every statement occupies its own line
print(name)`)}<p>FlowScript supports arithmetic, comparisons, boolean operators, property access and assignments.</p></section>
 <section id="flow-steps"><p className="eyebrow rose">03 / THE SHAPE OF A WORKFLOW</p><h2>Flows & steps</h2><p>A flow is the top-level workflow. Named steps run in order and appear individually in an execution trace.</p>{snippet(`flow first_workflow {
    step "Prepare" {
        print("Beginning")
    }

    step "Finish" {
        log("Finished successfully")
    }
}`)}<p>TaskKernel stores status, execution errors and step-level logs in PostgreSQL, so you can inspect the run afterward.</p></section>
 <section id="tasks-control-flow"><p className="eyebrow rose">04 / GO FURTHER</p><h2>Tasks & control flow</h2><p>Reusable tasks can accept arguments and return values. Use <code>if</code>/<code>else</code>, <code>while</code> and <code>for</code> for control flow. The language also has an <code>on_fail</code> handler for step failure handling.</p>{snippet(`flow decisions {
    task double(value: Number) {
        return value * 2
    }

    step "Calculate" {
        let numbers = [2, 4, 6]
        for n in numbers {
            if n > 2 {
                print(double(n))
            }
        }
    }
}`)}</section>
 <section id="available-built-ins"><p className="eyebrow rose">05 / WHAT YOU CAN CALL</p><h2>Available built-ins</h2><p>The public playground intentionally has a smaller set of built-ins than a self-hosted TaskKernel installation.</p><div className="docs-table"><div><strong>Playground allowed</strong><span><code>print</code>, <code>log</code>, <code>wait</code>, <code>retry</code>, <code>http_get</code></span></div><div><strong>Self-hosted only</strong><span>Other HTTP methods, database operations, event publishing and notifications.</span></div></div><p>The public demo accepts <code>http_get</code> only for these exact URLs:</p>{snippet(`https://jsonplaceholder.typicode.com/todos/1
https://jsonplaceholder.typicode.com/posts/1
https://jsonplaceholder.typicode.com/users/1`)}<p>For syntax beyond this quick reference, see the repository's <a href="https://github.com/Taranjeet303/taskkernel/blob/main/GRAMMAR.md" target="_blank" rel="noopener noreferrer">GRAMMAR.md <ArrowUpRight size={13}/></a>. Some historical examples in the repository target self-hosted mode and are not permitted in the public playground.</p></section>
 <section id="playground-limits"><p className="eyebrow rose">06 / SAFETY FIRST</p><h2>Playground limits</h2><div className="limit-grid"><div><b>20 KB</b><span>Script source</span></div><div><b>5/min</b><span>Execution submissions per IP</span></div><div><b>10/min</b><span>Script creations per IP</span></div><div><b>2</b><span>Active executions per visitor</span></div><div><b>10,000</b><span>Statement budget</span></div><div><b>256 KB</b><span>HTTP response cap</span></div><div><b>5 sec</b><span>Maximum wait()</span></div><div><b>500</b><span>Recorded log events</span></div></div><p>Sessions use a 7-day browser cookie. Scripts and execution history are visible only within the same visitor session. Clearing the cookie loses access to previously created scripts. There are no user accounts or cross-device synchronization.</p></section>
 <section id="api-reference"><p className="eyebrow rose">07 / UNDER THE HOOD</p><h2>API reference</h2><p>The interface uses the existing FastAPI endpoints. Execution requests require a previously saved script ID.</p><div className="endpoint-table">{[['GET','/health'],['POST','/scripts'],['GET','/scripts'],['GET','/scripts/{script_id}'],['DELETE','/scripts/{script_id}'],['POST','/scripts/{script_id}/run'],['GET','/executions'],['GET','/executions/{id}'],['GET','/executions/{id}/logs'],['GET','/executions/{id}/trace']].map(([method,path])=><div key={method+path}><span className={method==='POST'?'method post':method==='DELETE'?'method delete':'method'}>{method}</span><code>{path}</code></div>)}</div><p>Logs use <code>after_seq</code> pagination and return <code>next_after_seq</code>/<code>has_more</code>. Traces group recorded events by step and attempt and include a <code>trace_complete</code> flag. For interactive API documentation, use <code>http://localhost:8000/docs</code> while running the backend locally.</p></section>
 <div className="docs-next"><span>READY FOR THE REAL THING?</span><h3>Your first workflow is waiting.</h3><Link to="/playground" className="button primary">Try FlowScript <ArrowRight size={15}/></Link></div>
 </article></div>
 </>}
