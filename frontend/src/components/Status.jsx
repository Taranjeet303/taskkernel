import React from 'react'
import { AlertTriangle, CheckCircle2, Clock3, Loader2, MinusCircle } from 'lucide-react'
import { statusText } from '../lib/api.js'
const map = {succeeded:CheckCircle2,failed:AlertTriangle,submitted:Clock3,running:Loader2,timed_out:MinusCircle}
export function Status({status, small=false}) {
  const s = String(status||'unknown').toLowerCase()
  const I = map[s] || Clock3
  return <span className={`status-pill status-${s} ${small?'status-small':''}`}><I size={small?12:14} className={s==='running'?'spinning':''}/>{statusText(s)}</span>
}
