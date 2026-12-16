import React from 'react'
import {EventList} from './TraceView.jsx'

export function LogsView({logs=[], loading=false, error='', hasMore=false, onMore}) {
  if (error && !logs.length) return <p className="panel-error">{error}</p>
  if (!logs.length) return <div className="empty-state small-state"><p>{loading?'Loading recorded events…':'No logs for this execution yet.'}</p></div>
  return <div><EventList events={logs}/>{hasMore && <button className="button outline tiny load-more" disabled={loading} onClick={onMore}>{loading?'Loading…':'Load more events'}</button>}</div>
}

export function OutputView({logs=[], execution=null}) {
  const selected = logs.filter(e =>
    e.event_type === 'user_log' ||
    (e.name === 'print' && e.status === 'success')
  )

  const deduped = selected
    .filter((e, idx) =>
      !selected.some((other, j) =>
        j < idx && other.sequence === e.sequence
      )
    )
    .sort((a, b) => a.sequence - b.sequence)

  const formatValue = (value) => {
    if (typeof value === 'string') return value
    return JSON.stringify(value) ?? String(value)
  }

  const getOutput = (event) => {
    if (event.name === 'print') {
      if (Array.isArray(event.args?.values)) {
        return event.args.values.map(formatValue).join(' ')
      }
    }

    return event.message || event.name
  }

  return (
    <div className="console-output">
      {execution?.status === 'failed' && (
        <div className="console-error">
          {execution.error_type || 'Execution failed'}:
          {' '}
          {execution.error_message || 'Unknown error'}
          {' '}
          {execution.error_line
            ? `(line ${execution.error_line}${execution.error_col
                ? `, column ${execution.error_col}`
                : ''})`
            : ''}
        </div>
      )}

      {deduped.length ? (
        deduped.map(event => (
          <div key={event.sequence} className="console-line">
            <span>›</span>
            <pre>{getOutput(event)}</pre>
          </div>
        ))
      ) : (
        <p className="console-placeholder">
          {execution
            ? 'No print/log output recorded. Open Logs to inspect all events.'
            : 'The words your workflow speaks will appear here.'}
        </p>
      )}
    </div>
  )
}