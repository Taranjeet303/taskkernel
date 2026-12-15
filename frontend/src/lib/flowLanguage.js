import { loader } from '@monaco-editor/react'
import * as monaco from 'monaco-editor'
import EditorWorker from 'monaco-editor/esm/vs/editor/editor.worker?worker'

// Bundle the editor locally rather than requiring a CDN at runtime.
self.MonacoEnvironment = { getWorker: () => new EditorWorker() }
loader.config({ monaco })

const languageId = 'flowscript'
let registered = false
export function registerFlowScript() {
  if (registered) return
  registered = true
  monaco.languages.register({ id: languageId, extensions:['.flow'], aliases:['FlowScript'] })
  monaco.languages.setMonarchTokensProvider(languageId, {
    keywords: ['flow','task','step','let','if','else','while','for','in','return','on_fail','true','false','and','or','not'],
    builtins: ['print','log','wait','retry','http_get','http_post','http_put','http_patch','http_delete','db_query','db_insert','db_update','db_delete','publish_event','notify'],
    tokenizer: { root: [
      [/#.*$/, 'comment'],
      [/"(?:[^"\\]|\\.)*"/, 'string'],
      [/\b(?:true|false)\b/, 'constant'],
      [/[a-zA-Z_][\w]*/, { cases:{ '@keywords':'keyword', '@builtins':'predefined', '@default':'identifier' } }],
      [/\d+(?:\.\d+)?/, 'number'],
      [/[{}()[\]]/, '@brackets'],
      [/[=+*/<>!\-]+/, 'operator'],
    ] },
  })
  monaco.languages.setLanguageConfiguration(languageId, { comments: {lineComment:'#'}, brackets:[['{','}'],['(',')'],['[',']']], autoClosingPairs:[{open:'{',close:'}'},{open:'(',close:')'},{open:'[',close:']'},{open:'"',close:'"'}] })
  monaco.editor.defineTheme('taskkernel-paper', { base:'vs', inherit:true, rules:[
    {token:'keyword', foreground:'974F68',fontStyle:'bold'},
    {token:'predefined', foreground:'79563C'},
    {token:'string', foreground:'56816B'},
    {token:'number', foreground:'AD7B4A'},
    {token:'comment', foreground:'A8A098',fontStyle:'italic'},
    {token:'operator', foreground:'7D6679'},
  ], colors: {
    'editor.background':'#FFFCF8', 'editor.foreground':'#332F2E',
    'editorLineNumber.foreground':'#C8C1BA','editorLineNumber.activeForeground':'#956A78',
    'editor.lineHighlightBackground':'#F6F0EC','editor.selectionBackground':'#EED6DC',
    'editorCursor.foreground':'#8F5367', 'editorIndentGuide.background1':'#ECE3DC',
    'editorWhitespace.foreground':'#E5DDD5',
  } })
}
export { monaco, languageId }
