import React from 'react'
import {EventList} from './TraceView.jsx'

export function LogsView({logs=[], loading=false, error='', hasMore=false, onMore}) {
  if (error && !logs.length) return <p className="panel-error">{error}</p>
  if (!logs.length) return <div className="empty-state small-state"><p>{loading?'Loading recorded events…':'No logs for this execution yet.'}</p></div>
  return <div><EventList events={logs}/>{hasMore && <button className="button outline tiny load-more" disabled={loading} onClick={onMore}>{loading?'Loading…':'Load more events'}</button>}</div>
}

export function OutputView({logs=[], execution=null}) {
  // `print` and `log` emit user-facing events. Show recorded messages, not invented console output.
  const selected = logs.filter(e=>e.event_type==='user_log' || e.event_type==='print' || ['print','log'].includes(e.name) && e.event_type!=='step' && e.event_type!=='attempt')
  const deduped = selected.filter((e,idx)=>!selected.some((other,j)=>j<idx && other.sequence===e.sequence))
  return <div className="console-output">
    {execution?.status==='failed' && <div className="console-error">{execution.error_type||'Execution failed'}: {execution.error_message || 'Unknown error'} {execution.error_line ? `(line ${execution.error_line}${execution.error_col ? `, column ${execution.error_col}` : ''})`:''}</div>}
    {deduped.length ? deduped.map(x=><div key={x.sequence} className="console-line"><span>›</span><pre>{x.message || (x.args?JSON.stringify(x.args):x.name)}</pre></div>) : <p className="console-placeholder">{execution ? 'No print/log output recorded. Open Logs to inspect all events.' : 'The words your workflow speaks will appear here.'}</p>}
  </div>
}
