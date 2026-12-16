import React, {useState} from 'react'
import { ChevronDown, ChevronRight, CheckCircle2, Clock3, RefreshCcw } from 'lucide-react'
import { Status } from './Status.jsx'

export function EventList({ events = [], compact = false }) {
  if (!events.length) return <div className="empty-inline">No events recorded.</div>
  return <div className={`event-list ${compact?'compact':''}`}>{events.map((event, idx)=><div className="event-row" key={`${event.sequence}-${idx}`}>
    <span className="event-sequence">{String(event.sequence).padStart(2,'0')}</span>
    <span className={`event-marker event-${event.status}`} />
    <div className="event-content"><div className="event-main"><b>{event.name || event.event_type}</b><span className="muted">{event.status}</span>{event.duration_ms != null && <span className="muted">{event.duration_ms} ms</span>}</div><p>{event.message || event.event_type}</p>{(event.result_summary || event.args) && <details className="event-data"><summary>Details</summary><pre>{JSON.stringify({args:event.args,result:event.result_summary},null,2)}</pre></details>}</div>
  </div>)}</div>
}
function StepPanel({step}) {
  const [expanded, setExpanded] = useState(true)

  // Combine step events and attempt groups.
  const timeline = [
    ...(step.events || []).map(event => ({
      type: 'event',
      sequence: event.sequence,
      event
    })),

    ...(step.attempts || []).map(attempt => ({
      type: 'attempt',
      sequence: Math.min(
        ...(attempt.events || []).map(e => e.sequence)
      ),
      attempt
    }))
  ].sort((a, b) => a.sequence - b.sequence)

  return (
    <article className="trace-step">
      <button
        type="button"
        className="trace-step-head"
        onClick={() => setExpanded(x => !x)}
      >
        <span className="trace-index">
          {String(step.step_index).padStart(2, '0')}
        </span>

        <span className="trace-step-title">
          {step.step}
        </span>

        <Status status={step.status} small/>

        {step.duration_ms != null && (
          <span className="trace-duration">
            {step.duration_ms} ms
          </span>
        )}

        {expanded
          ? <ChevronDown size={16}/>
          : <ChevronRight size={16}/>
        }
      </button>

      {expanded && (
        <div className="trace-step-body">
          {timeline.map(item =>
            item.type === 'event' ? (
              <EventList
                key={`event-${item.sequence}`}
                events={[item.event]}
                compact
              />
            ) : (
              <div
                className="trace-attempt"
                key={`attempt-${item.attempt.attempt}`}
              >
                <div className="attempt-header">
                  <RefreshCcw size={13}/>
                  Attempt {item.attempt.attempt}
                  <Status
                    status={item.attempt.status}
                    small
                  />
                </div>

                <EventList
                  events={[...(item.attempt.events || [])]
                    .sort((a, b) => a.sequence - b.sequence)}
                  compact
                />
              </div>
            )
          )}
        </div>
      )}
    </article>
  )
}
export function TraceView({trace, loading=false, error=''}) {
  if (loading && !trace) return <div className="empty-state small-state"><Clock3 size={23}/><p>Gathering execution trace…</p></div>
  if (error && !trace) return <p className="panel-error">{error}</p>
  if (!trace) return <div className="empty-state small-state"><Clock3 size={24}/><p>Run a workflow to see its execution trace.</p></div>
  return <div className="trace-view">
    <div className="trace-overview"><div><span className="eyebrow">WORKFLOW TIMELINE</span><h3>{trace.steps?.length||0} step{trace.steps?.length===1?'':'s'} recorded</h3></div><div><Status status={trace.status}/><span className="trace-meta">{trace.duration_ms!=null?`${trace.duration_ms} ms`:'In progress'}</span></div></div>
    {trace.trace_complete===false && <p className="trace-note">This trace is partial or did not pass completeness checks. The recorded events are shown below.</p>}
    {trace.steps?.length>0 ? trace.steps.map(step=><StepPanel key={step.step_index} step={step}/>) : <p className="empty-inline">No structured steps recorded yet.</p>}
    {!!trace.ungrouped_events?.length && <section className="trace-ungrouped"><h4>Additional events</h4><EventList events={trace.ungrouped_events}/></section>}
  </div>
}
