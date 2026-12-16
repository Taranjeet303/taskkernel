import React, { useState } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import { ArrowUpRight, Github, Menu, X } from 'lucide-react'
import { Brand, BrandMark } from './Brand.jsx'

const pages = [['/','Home'],['/playground','Playground'],['/executions','Executions'],['/docs','Docs'],['/about','Behind TaskKernel']]
export function Layout({children}) {
  const [open,setOpen] = useState(false)
  const location = useLocation()
  const isHome = location.pathname === '/'
  return <div className="site-shell">
    <div className="utility-bar"><span>THE FLOWSCRIPT EXPERIENCE</span><span className="utility-right">AN INTERPRETER. AN EXECUTION ENGINE. A LITTLE CURIOSITY.</span></div>
    <header className="site-header">
      <div className="nav-inner">
        <Brand />
        <nav className={`nav-links ${open?'open':''}`} aria-label="Main navigation">
          {pages.map(([url,label])=><NavLink key={url} to={url} end={url==='/'} onClick={()=>setOpen(false)} className={({isActive})=>isActive?'active':''}>{label}</NavLink>)}
          <a className="nav-github-mobile" href="https://github.com/Taranjeet303/taskkernel" target="_blank" rel="noopener noreferrer">GitHub <ArrowUpRight size={14}/></a>
        </nav>
        <a className="nav-github" href="https://github.com/Taranjeet303/taskkernel" target="_blank" rel="noopener noreferrer"><Github size={16}/> GitHub <ArrowUpRight size={13}/></a>
        <button className="menu-button" onClick={()=>setOpen(!open)} aria-label={open?'Close menu':'Open menu'}>{open?<X size={22}/>:<Menu size={22}/>}</button>
      </div>
    </header>
    <main className={isHome ? 'home-main' : 'inner-main'}>
      {children}
    </main>
    <footer className="site-footer">
      <div className="footer-line"/>
      <div className="footer-top"><div><div className="footer-brand"><BrandMark size={32}/><span>TaskKernel</span></div><p>Complex workflows. Simple by design.</p></div><div className="footer-links"><Link to="/playground">Playground</Link><Link to="/docs">Documentation</Link><a href="https://github.com/Taranjeet303/taskkernel" target="_blank" rel="noopener noreferrer">Source code <ArrowUpRight size={12}/></a></div></div>
      <div className="footer-bottom"><span>Engineered by Taranjeet Kaur</span><span>Powered by FlowScript · © {new Date().getFullYear()}</span></div>
    </footer>
  </div>
}
