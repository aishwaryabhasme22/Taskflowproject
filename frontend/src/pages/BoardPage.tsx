import React, { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import toast from 'react-hot-toast'
import { tasksApi, Task } from '../services/api'

const COLUMNS: { key: Task['status']; label: string }[] = [
  { key: 'backlog', label: 'Backlog' },
  { key: 'in_progress', label: 'In progress' },
  { key: 'in_review', label: 'In review' },
  { key: 'done', label: 'Done' },
]

const PRIORITY_COLOR: Record<Task['priority'], string> = {
  low: '#639922',
  medium: '#EF9F27',
  high: '#E24B4A',
  urgent: '#A32D2D',
}

const TAG_COLOR: Record<string, { bg: string; text: string }> = {
  infra:   { bg: '#EEEDFE', text: '#534AB7' },
  backend: { bg: '#FAECE7', text: '#993C1D' },
  frontend:{ bg: '#E1F5EE', text: '#0F6E56' },
  devops:  { bg: '#FAEEDA', text: '#854F0B' },
  config:  { bg: '#E1F5EE', text: '#0F6E56' },
  database:{ bg: '#E1F5EE', text: '#0F6E56' },
  security:{ bg: '#FAEEDA', text: '#854F0B' },
}

function TaskCard({ task, onStatusChange, onDelete }: {
  task: Task
  onStatusChange: (id: number, status: Task['status']) => void
  onDelete: (id: number) => void
}) {
  const tagStyle = task.tag ? TAG_COLOR[task.tag] ?? { bg: '#F1EFE8', text: '#5F5E5A' } : null

  return (
    <div style={{
      background: 'var(--color-background-primary)',
      border: '0.5px solid var(--color-border-tertiary)',
      borderRadius: 8,
      padding: '10px 12px',
      cursor: 'pointer',
    }}>
      <p style={{ fontSize: 13, color: 'var(--color-text-primary)', lineHeight: 1.4, marginBottom: 8 }}>{task.title}</p>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        {tagStyle && task.tag ? (
          <span style={{ fontSize: 10, padding: '2px 7px', borderRadius: 4, fontWeight: 500, background: tagStyle.bg, color: tagStyle.text }}>{task.tag}</span>
        ) : <span />}
        {task.assignee && (
          <div style={{ width: 20, height: 20, borderRadius: '50%', background: '#CECBF6', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 9, fontWeight: 500, color: '#3C3489' }}>
            {task.assignee.full_name.split(' ').map(n => n[0]).join('').slice(0, 2)}
          </div>
        )}
      </div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 8, paddingTop: 8, borderTop: '0.5px solid var(--color-border-tertiary)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <div style={{ width: 7, height: 7, borderRadius: '50%', background: PRIORITY_COLOR[task.priority] }} />
          {task.due_date && (
            <span style={{ fontSize: 10, color: 'var(--color-text-tertiary)' }}>
              {new Date(task.due_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
            </span>
          )}
        </div>
        <div style={{ display: 'flex', gap: 4 }}>
          {task.status !== 'done' && (
            <button onClick={() => {
              const next: Task['status'][] = ['backlog', 'in_progress', 'in_review', 'done']
              const idx = next.indexOf(task.status)
              onStatusChange(task.id, next[idx + 1])
            }} style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', cursor: 'pointer', color: 'var(--color-text-secondary)' }}>
              Move →
            </button>
          )}
          <button onClick={() => onDelete(task.id)} style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: 'var(--color-background-secondary)', border: '0.5px solid var(--color-border-tertiary)', cursor: 'pointer', color: 'var(--color-text-tertiary)' }}>✕</button>
        </div>
      </div>
    </div>
  )
}

function NewTaskForm({ projectId, status, onClose }: { projectId: number; status: Task['status']; onClose: () => void }) {
  const [title, setTitle] = useState('')
  const [priority, setPriority] = useState<Task['priority']>('medium')
  const qc = useQueryClient()

  const { mutate, isPending } = useMutation({
    mutationFn: () => tasksApi.create({ title, project_id: projectId, status, priority }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['tasks', projectId] })
      toast.success('Task created')
      onClose()
    },
    onError: () => toast.error('Failed to create task'),
  })

  return (
    <div style={{ background: 'var(--color-background-primary)', border: '0.5px solid var(--color-border-secondary)', borderRadius: 8, padding: '10px 12px', display: 'flex', flexDirection: 'column', gap: 8 }}>
      <input autoFocus value={title} onChange={e => setTitle(e.target.value)} placeholder="Task title..." style={{ fontSize: 13, width: '100%' }}
        onKeyDown={e => { if (e.key === 'Enter' && title.trim()) mutate(); if (e.key === 'Escape') onClose() }} />
      <div style={{ display: 'flex', gap: 6 }}>
        <select value={priority} onChange={e => setPriority(e.target.value as Task['priority'])} style={{ fontSize: 12, flex: 1 }}>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>
        <button onClick={() => title.trim() && mutate()} disabled={isPending || !title.trim()} style={{ fontSize: 12, padding: '4px 10px', borderRadius: 6, background: '#534AB7', color: 'white', border: 'none', cursor: 'pointer' }}>Add</button>
        <button onClick={onClose} style={{ fontSize: 12, padding: '4px 8px', borderRadius: 6, border: '0.5px solid var(--color-border-tertiary)', background: 'transparent', cursor: 'pointer', color: 'var(--color-text-secondary)' }}>Cancel</button>
      </div>
    </div>
  )
}

export function BoardPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const pid = Number(projectId)
  const qc = useQueryClient()
  const [addingIn, setAddingIn] = useState<Task['status'] | null>(null)

  const { data: tasks = [], isLoading } = useQuery({
    queryKey: ['tasks', pid],
    queryFn: () => tasksApi.list({ project_id: pid }).then(r => r.data),
    enabled: !!pid,
  })

  const updateTask = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Task> }) => tasksApi.update(id, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tasks', pid] }),
    onError: () => toast.error('Update failed'),
  })

  const deleteTask = useMutation({
    mutationFn: (id: number) => tasksApi.delete(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['tasks', pid] }); toast.success('Task deleted') },
    onError: () => toast.error('Delete failed'),
  })

  if (isLoading) return <div style={{ padding: 24, color: 'var(--color-text-secondary)', fontSize: 14 }}>Loading board...</div>

  return (
    <div style={{ display: 'flex', gap: 12, padding: '0 20px 16px', overflowX: 'auto', flex: 1 }}>
      {COLUMNS.map(col => {
        const colTasks = tasks.filter(t => t.status === col.key)
        return (
          <div key={col.key} style={{ width: 210, flexShrink: 0, display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '6px 0 4px' }}>
              <span style={{ fontSize: 12, fontWeight: 500, color: 'var(--color-text-secondary)' }}>{col.label}</span>
              <span style={{ fontSize: 11, background: 'var(--color-background-secondary)', color: 'var(--color-text-tertiary)', borderRadius: 10, padding: '1px 7px' }}>{colTasks.length}</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, flex: 1 }}>
              {colTasks.map(task => (
                <TaskCard
                  key={task.id}
                  task={task}
                  onStatusChange={(id, status) => updateTask.mutate({ id, data: { status } })}
                  onDelete={(id) => deleteTask.mutate(id)}
                />
              ))}
              {addingIn === col.key
                ? <NewTaskForm projectId={pid} status={col.key} onClose={() => setAddingIn(null)} />
                : (
                  <button onClick={() => setAddingIn(col.key)} style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '7px 10px', borderRadius: 8, fontSize: 12, color: 'var(--color-text-tertiary)', cursor: 'pointer', border: '0.5px dashed var(--color-border-tertiary)', background: 'transparent', textAlign: 'left' }}>
                    + Add task
                  </button>
                )}
            </div>
          </div>
        )
      })}
    </div>
  )
}
