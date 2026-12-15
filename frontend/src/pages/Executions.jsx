import React,{useState,useEffect,useCallback,useRef} from 'react'
import {useSearchParams, Link} from 'react-router-dom'
import {ArrowRight, Clock3, ChevronLeft, ChevronRight, RefreshCw, Search, ExternalLink, AlertTriangle} from 'lucide-react'
import {api,TERMINAL,prettyDate,shortId} from '../lib/api.js'
import {Status} from '../components/Status.jsx'
import {TraceView} from '../components/TraceView.jsx'
import {LogsView} from '../components/LogsView.jsx'

export default function Executions(){
 const [searchParams,setSearchParams] = useSearchParams()
 const selectedId=searchParams.get('id') || ''
 const [status,setStatus]=useState('')
 const [offset,setOffset]=useState(0)
 const [list,setList]=useState({items:[],total:0,limit:15})
 const [loading,setLoading]=useState(true)
 const [error,setError]=useState('')
 const [detail,setDetail]=useState(null)
 const [trace,setTrace]=useState(null)
 const [logs,setLogs]=useState([])
 const [logCursor,setLogCursor]=useState(0)
 const [hasMore,setHasMore]=useState(false)
 const [detailLoading,setDetailLoading]=useState(false)
 const [detailError,setDetailError]=useState('')
 const [tab,setTab]=useState('trace')
 const requestSeq=useRef(0)
 const loadList=useCallback(async(silent=false)=>{if(!silent)setLoading(true);try{let x=await api.listExecutions({limit:15,offset,status});setList(x);setError('')}catch(e){setError(e.message)}finally{setLoading(false)}},[offset,status])
 useEffect(()=>{loadList()},[loadList])
 useEffect(()=>{if(!selectedId){setDetail(null);setTrace(null);setLogs([]);return}
  const seq=++requestSeq.current;setDetail(null);setTrace(null);setLogs([]);setLogCursor(0);setHasMore(false);setDetailLoading(true);setDetailError('')
  const refresh=async()=>{try{const d=await api.getExecution(selectedId);if(seq!==requestSeq.current)return;setDetail(d);const [t,l]=await Promise.allSettled([api.getTrace(selectedId),api.getLogs(selectedId,{limit:100,after_seq:0})]);if(seq!==requestSeq.current)return;if(t.status==='fulfilled')setTrace(t.value);if(l.status==='fulfilled'){setLogs(l.value.items||[]);setLogCursor(l.value.next_after_seq);setHasMore(l.value.has_more)}setDetailError('');if(!TERMINAL.has(d.status))return false;return true}catch(e){if(seq===requestSeq.current)setDetailError(e.message);return true}finally{if(seq===requestSeq.current)setDetailLoading(false)}}
  let stopped=false;const poll=async()=>{if(stopped)return;const done=await refresh();if(!done && !stopped)timer=setTimeout(poll,1800)};let timer;poll();return()=>{stopped=true;clearTimeout(timer);requestSeq.current++}
 },[selectedId])
 const more=async()=>{if(!selectedId)return;setDetailLoading(true);try{const l=await api.getLogs(selectedId,{limit:100,after_seq:logCursor});setLogs(old=>[...old,...l.items]);setLogCursor(l.next_after_seq);setHasMore(l.has_more)}catch(e){setDetailError(e.message)}finally{setDetailLoading(false)}}
 return <><section className="page-hero executions-hero"><div className="page-container"><div className="mini-rule"><span className="mini-rule-line"/> EXECUTION JOURNAL</div><h1>Every run has <em>a story.</em></h1><p>Your visitor's execution history, preserved in the TaskKernel backend.</p></div></section>
 <div className="page-container executions-layout"><section className="execution-list-panel"><div className="history-toolbar"><div><h2>Execution history</h2><span>{list.total} recorded run{list.total===1?'':'s'}</span></div><button className="icon-button" title="Refresh history" onClick={()=>loadList()}><RefreshCw size={18}/></button></div><div className="history-filters"><label htmlFor="history-status">Status</label><select id="history-status" value={status} onChange={e=>{setStatus(e.target.value);setOffset(0)}}><option value="">All statuses</option>{['submitted','running','succeeded','failed','timed_out'].map(x=><option key={x} value={x}>{x.replace('_',' ')}</option>)}</select></div>
 {error && <div className="panel-error">{error}</div>}
 {loading && <div className="list-loading">Loading execution history…</div>}
 {!loading && !list.items?.length && <div className="history-empty"><Clock3 size={28}/><h3>No runs to show yet.</h3><p>Try your first workflow in the playground.</p><Link to="/playground" className="text-link wine">Open playground <ArrowRight size={15}/></Link></div>}
 <div className="history-items">{list.items?.map(item=><button key={item.id} onClick={()=>setSearchParams({id:item.id})} className={`history-row ${selectedId===item.id?'selected':''}`}><span className="history-icon"><Clock3 size={18}/></span><span className="history-info"><b>{shortId(item.id)}</b><small>{prettyDate(item.started_at)}</small></span><span className="history-status"><Status status={item.status} small/><ChevronRight size={15}/></span></button>)}</div>
 {list.total>15 && <div className="history-pagination"><button disabled={!offset} onClick={()=>setOffset(x=>Math.max(0,x-15))}><ChevronLeft size={16}/> Previous</button><span>{offset+1}–{Math.min(offset+15,list.total)} of {list.total}</span><button disabled={offset+15>=list.total} onClick={()=>setOffset(x=>x+15)}>Next <ChevronRight size={16}/></button></div>}
 </section>
 <section className="execution-detail-panel">{!selectedId ? <div className="detail-prompt"><span className="detail-prompt-icon"><Search size={27}/></span><h2>Choose a run to explore.</h2><p>Inspect its status, errors, logs, and step-by-step trace. Nothing happens behind the curtain here.</p></div> : <><div className="detail-top"><div><p className="eyebrow rose">EXECUTION DETAILS</p><h2>{shortId(selectedId)} <span className="muted">/ run</span></h2></div>{detail && <Status status={detail.status}/>}</div>{detailError&&<p className="panel-error">{detailError}</p>}
 {detail&&<div className="detail-summary"><div><span>Started</span><strong>{prettyDate(detail.started_at)}</strong></div><div><span>Finished</span><strong>{prettyDate(detail.finished_at)}</strong></div><div><span>Error classification</span><strong>{detail.error_type||'None'}</strong></div></div>}
 {detail?.error_message&&<div className="execution-error-box"><AlertTriangle size={17}/><div><b>{detail.exception_type || detail.error_type || 'Execution error'}</b><p>{detail.error_message}</p>{detail.error_line&&<small>Line {detail.error_line}{detail.error_col?`, column ${detail.error_col}`:''}</small>}</div></div>}
 {detail&&<div className="detail-tabs"><button className={tab==='trace'?'active':''} onClick={()=>setTab('trace')}>Step trace</button><button className={tab==='logs'?'active':''} onClick={()=>setTab('logs')}>Raw logs</button></div>}
 <div className="detail-tab-content">{tab==='trace'?<TraceView trace={trace} loading={detailLoading} error={detailError}/>:<LogsView logs={logs} loading={detailLoading} hasMore={hasMore} onMore={more} error={detailError}/>}</div></>}
 </section></div></>}
