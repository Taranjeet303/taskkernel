import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Editor from '@monaco-editor/react'
import { ArrowRight, ArrowUpRight, Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Clock3, Code2, Copy, Download, FileCode2, FilePlus2, FolderOpen, History, Loader2, PanelLeftClose, PanelLeftOpen, Play, RotateCcw, Save, ShieldCheck, Sparkles, Terminal, UploadCloud, X } from 'lucide-react'
import {api, TERMINAL, shortId, statusText} from '../lib/api.js'
import {defaultExample, examples} from '../lib/examples.js'
import {registerFlowScript, languageId} from '../lib/flowLanguage.js'
import {Status} from '../components/Status.jsx'
import {LogsView,OutputView} from '../components/LogsView.jsx'
import {TraceView} from '../components/TraceView.jsx'

registerFlowScript()
const MAX_SOURCE = 20*1024
const utf8Size = (s) => new TextEncoder().encode(s).length

export default function Playground(){
 const navigate=useNavigate()
 const [sidebarOpen,setSidebarOpen]=useState(true)
 const [code,setCode]=useState(defaultExample.code)
 const [name,setName]=useState('main.flow')
 const [chosenExample,setChosenExample]=useState('hello')
 const [scripts,setScripts]=useState([])
 const [saved,setSaved]=useState(null)
 const [savedSnapshot,setSavedSnapshot]=useState(null)
 const [running,setRunning]=useState(false)
 const [saving,setSaving]=useState(false)
 const [execution,setExecution]=useState(null)
 const [logs,setLogs]=useState([])
 const [trace,setTrace]=useState(null)
 const [cursor,setCursor]=useState(0)
 const [hasMore,setHasMore]=useState(false)
 const [activeTab,setActiveTab]=useState('output')
 const [error,setError]=useState('')
 const [info,setInfo]=useState('')
 const [loadingSaved,setLoadingSaved]=useState(true)
 const [logsLoading,setLogsLoading]=useState(false)
 const [sessionAlert,setSessionAlert]=useState(false)
 const fileInput=useRef(null)
 const editorRef=useRef(null)
 const monacoRef = useRef(null)
 const executedSourceRef = useRef(null)
 const runSeq=useRef(0)
 const newScriptTimer=useRef(null)
 const dirty=!saved || savedSnapshot !== `${name}\n${code}`
 const large=utf8Size(code)>MAX_SOURCE
 useEffect(() => {
  const editor = editorRef.current
  const monaco = monacoRef.current
  const model = editor?.getModel()

  if (!editor || !monaco || !model) return

  // Clear previous execution markers.
  monaco.editor.setModelMarkers(
    model,
    'flowscript-execution',
    []
  )

  // Only highlight errors belonging to the current source.
  if (
    running ||
    execution?.status !== 'failed' ||
    !execution.error_line ||
    executedSourceRef.current !== code
  ) {
    return
  }

  const line = Math.min(
    Math.max(1, execution.error_line),
    model.getLineCount()
  )

  const column = Math.min(
    Math.max(1, execution.error_col || 1),
    model.getLineMaxColumn(line)
  )

  const word = model.getWordAtPosition({
    lineNumber: line,
    column: column
  })

  const startColumn = word?.startColumn ?? column

  const endColumn = word?.endColumn ??
    Math.min(column + 1, model.getLineMaxColumn(line))

  monaco.editor.setModelMarkers(
    model,
    'flowscript-execution',
    [
      {
        severity: monaco.MarkerSeverity.Error,
        message: execution.error_message || 'Execution failed',
        source: 'FlowScript',
        startLineNumber: line,
        startColumn: startColumn,
        endLineNumber: line,
        endColumn: endColumn
      }
    ]
  )

  editor.revealLineInCenter(line)

}, [execution, code, running])
 const refreshScripts=useCallback(async()=>{try{const data=await api.listScripts({limit:100});setScripts(data.items||[]);setSessionAlert(false)}catch(e){setSessionAlert(true);setError(e.message)}finally{setLoadingSaved(false)}},[])
 // Important: call GET /scripts first, to establish a visitor cookie before concurrent requests.
 useEffect(()=>{refreshScripts();return()=>{runSeq.current++;clearTimeout(newScriptTimer.current)}},[refreshScripts])
 const chooseTemplate=(example)=>{if(running)return;setCode(example.code);setName(`${example.key}.flow`);setChosenExample(example.key);setSaved(null);setSavedSnapshot(null);setExecution(null);setTrace(null);setLogs([]);setCursor(0);setHasMore(false);setActiveTab('output');setError('');setInfo(`Loaded “${example.name}”. Run it to see real output.`)}
 const newScript=()=>{if(running)return;setName('untitled.flow');setCode(`flow my_first_flow {\n    step "Start" {\n        print("Hello, TaskKernel")\n    }\n}\n`);setChosenExample('');setSaved(null);setSavedSnapshot(null);setExecution(null);setTrace(null);setLogs([]);setError('');setInfo('New local draft. Save or run to create a script.')}
 const loadScript=async(id)=>{if(running)return;try{setError('');const script=await api.getScript(id);setName(script.name);setCode(script.source);setSaved(script);setSavedSnapshot(`${script.name}\n${script.source}`);setExecution(null);setTrace(null);setLogs([]);setChosenExample('');setInfo(`Opened saved script ${shortId(script.id)}.`)}catch(e){setError(e.message)}}
 const saveScript=async()=>{if(large)throw new Error('Your script exceeds the playground limit of 20 KB.');if(!code.trim())throw new Error('Write a workflow before saving.');if(!name.trim())throw new Error('Give your script a name.');if(!dirty&&saved)return saved;setSaving(true);try{const s=await api.createScript({name:name.trim().slice(0,255),source:code});setSaved(s);setSavedSnapshot(`${name}\n${code}`);setScripts(old=>[s,...old].slice(0,100));setInfo('Saved as a new script. Existing saved scripts remain unchanged.');return s}finally{setSaving(false)}}
 const pollExecution=async(id,seq)=>{let rounds=0;while(seq===runSeq.current && rounds<120){rounds++;await new Promise(r=>setTimeout(r,1600));if(seq!==runSeq.current)return;try{const d=await api.getExecution(id);if(seq!==runSeq.current)return;setExecution(d);const [l,t]=await Promise.allSettled([api.getLogs(id,{limit:100,after_seq:0}),api.getTrace(id)]);if(seq!==runSeq.current)return;if(l.status==='fulfilled'){setLogs(l.value.items||[]);setCursor(l.value.next_after_seq||0);setHasMore(Boolean(l.value.has_more))}if(t.status==='fulfilled')setTrace(t.value);if(t.status==='rejected'&&TERMINAL.has(d.status))setInfo(`Trace unavailable: ${t.reason.message}`);if(TERMINAL.has(d.status)){setRunning(false);setInfo(d.status==='succeeded'?'Workflow completed. Your real execution is ready to inspect.':'The workflow finished with an error. Inspect the result below.');setActiveTab(d.status==='failed'?'errors':'output');return}}catch(e){setRunning(false);setError(e.message);return}}
 if(seq===runSeq.current){setRunning(false);setInfo('Automatic polling ended. The execution may still be running; open its history to inspect the latest state.')}}
 const run=async()=>{if(running||saving)return;executedSourceRef.current = code;const seq=++runSeq.current;setError('');setInfo('');setExecution(null);setLogs([]);setTrace(null);setCursor(0);setHasMore(false);setRunning(true);setActiveTab('output');try{const s=await saveScript();if(seq!==runSeq.current)return;const exec=await api.runScript(s.id);if(seq!==runSeq.current)return;setExecution(exec);setInfo(`Submitted execution ${shortId(exec.id)}. Waiting for the worker…`);pollExecution(exec.id,seq)}catch(e){if(seq===runSeq.current){setRunning(false);setError(e.message)}}}
 const saveOnly=async()=>{setError('');setInfo('');try{await saveScript()}catch(e){setError(e.message)}}
 const showExample=(e)=>{if(!e)return;const file=e.target.files?.[0];e.target.value='';if(!file)return;if(!file.name.toLowerCase().endsWith('.flow')){setError('Choose a .flow file.');return}if(file.size>MAX_SOURCE){setError('The .flow file must be no larger than 20 KB.');return}const reader=new FileReader();reader.onload=()=>{setCode(String(reader.result));setName(file.name.slice(0,255));setSaved(null);setSavedSnapshot(null);setChosenExample('');setError('');setInfo('Imported as a local draft. Nothing uploaded until you save or run.')};reader.onerror=()=>setError('Could not read that file.');reader.readAsText(file)}
 const download=()=>{const blob=new Blob([code],{type:'text/plain;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name.endsWith('.flow')?name:`${name||'workflow'}.flow`;a.click();URL.revokeObjectURL(url)}
 const moreLogs=async()=>{if(!execution)return;setLogsLoading(true);try{const l=await api.getLogs(execution.id,{limit:100,after_seq:cursor});setLogs(old=>[...old,...(l.items||[])]);setCursor(l.next_after_seq);setHasMore(l.has_more)}catch(e){setError(e.message)}finally{setLogsLoading(false)}}
 const tabs=[['output','Output'],['logs','Logs'],['trace','Step trace'],['errors','Errors']]
 return <div className="playground-shell">
 <div className="playground-intro"><div><span className="eyebrow rose">THE INTERACTIVE WORKSPACE</span><h1>A little space to <em>experiment.</em></h1></div><div className="playground-intro-side"><span className="demo-dot"/> PUBLIC PLAYGROUND <span className="intro-divider"/> <Link to="/docs">Language guide <ArrowUpRight size={13}/></Link></div></div>
 <div className="playground-app">
 <aside className={`workspace-sidebar ${sidebarOpen?'':'collapsed'}`}>
  <div className="sidebar-head"><span>YOUR WORKSPACE</span><button title={sidebarOpen?'Collapse sidebar':'Expand sidebar'} className="bare-icon" onClick={()=>setSidebarOpen(x=>!x)}>{sidebarOpen?<PanelLeftClose size={18}/>:<PanelLeftOpen size={19}/>}</button></div>
  {sidebarOpen&&<><div className="workspace-side-actions"><button onClick={newScript} disabled={running}><FilePlus2 size={16}/> New script</button><button onClick={()=>fileInput.current?.click()} disabled={running}><FolderOpen size={16}/> Open .flow file</button><input ref={fileInput} type="file" accept=".flow,text/plain" hidden onChange={showExample}/><button onClick={download}><Download size={16}/> Download .flow</button></div>
  <div className="sidebar-heading"><span>EXAMPLE FLOWS</span><span>04</span></div><div className="example-list">{examples.map(ex=><button key={ex.key} disabled={running} onClick={()=>chooseTemplate(ex)} className={`example-item ${chosenExample===ex.key?'current':''}`}><span className="example-item-icon"><FileCode2 size={16}/></span><span><strong>{ex.name}</strong><small>{ex.eyebrow}</small></span>{chosenExample===ex.key&&<span className="example-selected-dot"/>}</button>)}</div>
  <div className="sidebar-heading saved-heading"><span>YOUR SAVED SCRIPTS</span><button className="bare-icon" title="Refresh saved scripts" onClick={refreshScripts}><RotateCcw size={14}/></button></div><div className="saved-list">{loadingSaved&&<span className="saved-note">Loading…</span>}{!loadingSaved&&scripts.length===0&&<span className="saved-note">Your saved scripts will appear here.</span>}{scripts.map(s=><button disabled={running} key={s.id} onClick={()=>loadScript(s.id)} title={s.name}><FileCode2 size={14}/><span>{s.name}</span>{s.id===saved?.id&&<Check size={14}/>}</button>)}</div>
  <div className="workspace-sidebar-foot"><ShieldCheck size={18}/><div><b>Safe by design</b><p>Restricted built-ins, isolated visitor sessions, and strict resource limits.</p></div></div></>}
 </aside>
 <div className="workspace-main"><div className="workspace-editor-head"><div className="workspace-file-tab"><FileCode2 size={15}/><input aria-label="Script name" value={name} onChange={e=>{setName(e.target.value);setChosenExample('')}} maxLength={255}/>{dirty&&<span className="unsaved-dot" title="Unsaved changes"/>}</div><div className="editor-head-right"><span className="language-chip">FLOW</span><span className={`bytes-indicator ${large?'over-limit':''}`}>{(utf8Size(code)/1024).toFixed(1)} / 20 KB</span></div></div>
 <div className="editor-surface"><Editor height="100%" defaultLanguage={languageId} language={languageId} theme="taskkernel-paper" value={code} onChange={v=>setCode(v||'')} onMount={(editor, monaco) => {
  editorRef.current = editor
  monacoRef.current = monaco
}} options={{fontFamily:'"JetBrains Mono", "DM Mono", Consolas, monospace',fontSize:13.5,lineHeight:23,lineNumbers:'on',minimap:{enabled:false},scrollBeyondLastLine:false,automaticLayout:true,tabSize:4,insertSpaces:true,wordWrap:'on',padding:{top:21,bottom:21},renderWhitespace:'selection',smoothScrolling:true,overviewRulerBorder:false,bracketPairColorization:{enabled:true},glyphMargin:false,folding:true,readOnly:running}} loading={<div className="monaco-loading"><Loader2 size={21} className="spinning"/> Preparing your editor…</div>}/></div>
 <div className="workspace-runbar"><div className="runbar-left"><span className="ready-dot"/> {running?'Execution in progress…':dirty?'Unsaved changes — Run will save a new copy.':'Ready to execute'} {saved&&<span className="runbar-id">#{shortId(saved.id)}</span>}</div><div className="runbar-buttons"><button className="button subtle small" onClick={saveOnly} disabled={running||saving||large}><Save size={15}/>{saving?'Saving…':'Save script'}</button><button className="button primary small run-button" onClick={run} disabled={running||saving||large}>{running?<Loader2 size={16} className="spinning"/>:<Play size={15} fill="currentColor"/>}{running?'Running…':'Run workflow'}</button></div></div>
 {error&&<div className="workspace-alert error-alert" role="alert">{error}<button aria-label="Dismiss error" onClick={()=>setError('')}><X size={14}/></button></div>}
 {info&&!error&&<div className="workspace-alert info-alert">{info}<button aria-label="Dismiss message" onClick={()=>setInfo('')}><X size={14}/></button></div>}
 <div className="workspace-output"><div className="output-topline"><div className="output-tabs" role="tablist">{tabs.map(([key,label])=><button type="button" role="tab" aria-selected={activeTab===key} className={activeTab===key?'active':''} key={key} onClick={()=>setActiveTab(key)}>{label}{key==='errors'&&execution?.error_message&&<span className="tab-dot"/>}</button>)}</div><div className="output-context">{execution?<><Status status={execution.status} small/><button title="Open full execution details" onClick={()=>navigate(`/executions?id=${execution.id}`)}>View details <ArrowUpRight size={13}/></button></>:<span>NO EXECUTION YET</span>}</div></div>
 <div className="output-panel" role="tabpanel">{activeTab==='output'&&<OutputView execution={execution} logs={logs}/ >}{activeTab==='logs'&&<LogsView logs={logs} error="" hasMore={hasMore} loading={logsLoading} onMore={moreLogs}/ >}{activeTab==='trace'&&<TraceView trace={trace} loading={running}/ >}{activeTab==='errors'&&<div className="error-pane">{execution?.error_message?<><h3>{execution.error_type||'Execution error'}</h3><p>{execution.error_message}</p><small>{execution.exception_type||''} {execution.error_line?` · line ${execution.error_line}${execution.error_col?`, column ${execution.error_col}`:''}`:''}</small></>:<div className="empty-state small-state"><Check size={23}/><p>No execution error to display.</p></div>}</div>}</div>
 </div></div></div>
 <div className="playground-endnote"><span>✳</span> A small language, a lot of moving parts. <Link to="/about">See what makes TaskKernel tick <ArrowRight size={14}/></Link></div>
 </div>
}
