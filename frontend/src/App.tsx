import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate, Link, useParams, useNavigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query'
import { Toaster } from 'react-hot-toast'
import { useAuthStore } from './store/authStore'
import { LoginPage, RegisterPage } from './pages/AuthPages'
import { BoardPage } from './pages/BoardPage'
import { projectsApi } from './services/api'

const qc = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 30_000 } } })

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore()
  return isAuthenticated ? <>{children}</> : <Navigate to="/login" replace />
}

function Sidebar() {
  const { logout, user } = useAuthStore()
  const { projectId } = useParams<{ projectId?: string }>()
  const navigate = useNavigate()
  const { data: projects = [] } = useQuery({
    queryKey: ['projects'],
    queryFn: () => projectsApi.list().then(r => r.data),
  })

  const initials = user?.full_name.split(' ').map(n => n[0]).join('').slice(0, 2) ?? '??'

  return (
    <div style={{ width: 200, background: 'var(--color-background-primary)', borderRight: '0.5px solid var(--color-border-tertiary)', display: 'flex', flexDirection: 'column', padding: '16px 0', flexShrink: 0 }}>
      <div style={{ padding: '0 16px 20px', fontSize: 16, fontWeight: 500, display: 'flex', alignItems: 'center', gap: 8 }}>
        <div style={{ width: 24, height: 24, borderRadius: 6, background: '#534AB7', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M2 7l4 4 6-8" stroke="white" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/></svg>
        </div>
        TaskFlow
      </div>
      <p style={{ fontSize: 11, color: 'var(--color-text-tertiary)', padding: '0 16px 6px', letterSpacing: '.05em', textTransform: 'uppercase' }}>Projects</p>
      {projects.map(p => (
        <Link key={p.id} to={`/board/${p.id}`} style={{
          display: 'flex', alignItems: 'center', gap: 10, padding: '8px 16px',
          fontSize: 13, textDecoration: 'none',
          color: String(p.id) === projectId ? '#3C3489' : 'var(--color-text-secondary)',
          background: String(p.id) === projectId ? '#EEEDFE' : 'transparent',
          fontWeight: String(p.id) === projectId ? 500 : 400,
        }}>
          <div style={{ width: 8, height: 8, borderRadius: '50%', background: p.color, flexShrink: 0 }} />
          {p.name}
        </Link>
      ))}
      <button onClick={() => {
        const name = window.prompt('Project name:')
        if (name) projectsApi.create({ name }).then(r => { qc.invalidateQueries({ queryKey: ['projects'] }); navigate(`/board/${r.data.id}`) })
      }} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '8px 16px', fontSize: 13, color: 'var(--color-text-tertiary)', background: 'transparent', border: 'none', cursor: 'pointer', textAlign: 'left' }}>
        + New project
      </button>
      <div style={{ flex: 1 }} />
      <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '12px 16px', borderTop: '0.5px solid var(--color-border-tertiary)' }}>
        <div style={{ width: 28, height: 28, borderRadius: '50%', background: '#CECBF6', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 11, fontWeight: 500, color: '#3C3489', flexShrink: 0 }}>{initials}</div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <p style={{ fontSize: 13, color: 'var(--color-text-primary)', margin: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{user?.full_name}</p>
        </div>
        <button onClick={logout} title="Sign out" style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'var(--color-text-tertiary)', fontSize: 16, padding: 0 }}>⎋</button>
      </div>
    </div>
  )
}

function AppLayout() {
  const { fetchMe } = useAuthStore()
  useEffect(() => { fetchMe() }, [])

  return (
    <div style={{ display: 'flex', height: '100vh', background: 'var(--color-background-tertiary)' }}>
      <Sidebar />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <Routes>
          <Route path="/board/:projectId" element={<BoardPage />} />
          <Route path="/" element={<div style={{ padding: 40, color: 'var(--color-text-secondary)', fontSize: 14 }}>Select a project from the sidebar to open the board.</div>} />
        </Routes>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Toaster position="top-right" />
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/*" element={<ProtectedRoute><AppLayout /></ProtectedRoute>} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
