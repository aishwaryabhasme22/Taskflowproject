import axios, { AxiosInstance, InternalAxiosRequestConfig } from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

const api: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

let isRefreshing = false
let queue: Array<(token: string) => void> = []

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      if (isRefreshing) {
        return new Promise((resolve) => {
          queue.push((token) => {
            original.headers.Authorization = `Bearer ${token}`
            resolve(api(original))
          })
        })
      }
      isRefreshing = true
      try {
        const refresh = localStorage.getItem('refresh_token')
        if (!refresh) throw new Error('No refresh token')
        const { data } = await axios.post(`${BASE_URL}/api/auth/refresh`, {
          refresh_token: refresh,
        })
        localStorage.setItem('access_token', data.access_token)
        localStorage.setItem('refresh_token', data.refresh_token)
        queue.forEach((cb) => cb(data.access_token))
        queue = []
        original.headers.Authorization = `Bearer ${data.access_token}`
        return api(original)
      } catch {
        localStorage.clear()
        window.location.href = '/login'
      } finally {
        isRefreshing = false
      }
    }
    return Promise.reject(error)
  }
)

export interface User {
  id: number
  email: string
  username: string
  full_name: string
  avatar_url?: string
  is_active: boolean
  created_at: string
}

export interface Project {
  id: number
  name: string
  description?: string
  color: string
  status: string
  owner_id: number
  owner: User
  members: User[]
  task_count: number
  created_at: string
}

export interface Task {
  id: number
  title: string
  description?: string
  status: 'backlog' | 'in_progress' | 'in_review' | 'done'
  priority: 'low' | 'medium' | 'high' | 'urgent'
  due_date?: string
  tag?: string
  project_id: number
  assignee_id?: number
  assignee?: User
  creator: User
  position: number
  created_at: string
  updated_at?: string
}

export const authApi = {
  register: (data: { email: string; username: string; full_name: string; password: string }) =>
    api.post<User>('/api/auth/register', data),
  login: (email: string, password: string) =>
    api.post<{ access_token: string; refresh_token: string; token_type: string }>(
      '/api/auth/login',
      null,
      { params: { email, password } }
    ),
}

export const usersApi = {
  me: () => api.get<User>('/api/users/me'),
  update: (data: Partial<User>) => api.patch<User>('/api/users/me', data),
  search: (q: string) => api.get<User[]>('/api/users/search', { params: { q } }),
}

export const projectsApi = {
  list: () => api.get<Project[]>('/api/projects/'),
  get: (id: number) => api.get<Project>(`/api/projects/${id}`),
  create: (data: { name: string; description?: string; color?: string }) =>
    api.post<Project>('/api/projects/', data),
  update: (id: number, data: Partial<Project>) => api.patch<Project>(`/api/projects/${id}`, data),
  addMember: (projectId: number, userId: number) =>
    api.post<Project>(`/api/projects/${projectId}/members/${userId}`),
}

export const tasksApi = {
  list: (params?: { project_id?: number; status?: string; assignee_id?: number }) =>
    api.get<Task[]>('/api/tasks/', { params }),
  get: (id: number) => api.get<Task>(`/api/tasks/${id}`),
  create: (data: Partial<Task> & { project_id: number; title: string }) =>
    api.post<Task>('/api/tasks/', data),
  update: (id: number, data: Partial<Task>) => api.patch<Task>(`/api/tasks/${id}`, data),
  delete: (id: number) => api.delete(`/api/tasks/${id}`),
}

export default api
