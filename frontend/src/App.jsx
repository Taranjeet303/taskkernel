import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from './components/Layout.jsx'
import Home from './pages/Home.jsx'
import Playground from './pages/Playground.jsx'
import Executions from './pages/Executions.jsx'
import Docs from './pages/Docs.jsx'
import About from './pages/About.jsx'

export default function App() {
  return <Layout><Routes>
    <Route path="/" element={<Home/>}/>
    <Route path="/playground" element={<Playground/>}/>
    <Route path="/executions" element={<Executions/>}/>
    <Route path="/docs" element={<Docs/>}/>
    <Route path="/about" element={<About/>}/>
    <Route path="*" element={<Navigate to="/" replace/>}/>
  </Routes></Layout>
}
