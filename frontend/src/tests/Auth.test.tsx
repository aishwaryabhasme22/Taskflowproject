import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import '@testing-library/jest-dom'

vi.mock('../store/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('../services/api', () => ({
  authApi: {
    login: vi.fn(),
    register: vi.fn(),
  },
  usersApi: { me: vi.fn() },
  projectsApi: { list: vi.fn(() => Promise.resolve({ data: [] })) },
  tasksApi: { list: vi.fn(() => Promise.resolve({ data: [] })) },
}))

import { useAuthStore } from '../store/authStore'
import { LoginPage, RegisterPage } from '../pages/AuthPages'

const mockAuth = {
  login: vi.fn(),
  register: vi.fn(),
  logout: vi.fn(),
  isLoading: false,
  isAuthenticated: false,
  user: null,
  fetchMe: vi.fn(),
}

beforeEach(() => {
  vi.mocked(useAuthStore).mockReturnValue(mockAuth)
})

describe('LoginPage', () => {
  it('renders login form', () => {
    render(<MemoryRouter><LoginPage /></MemoryRouter>)
    expect(screen.getByPlaceholderText('you@example.com')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('••••••••')).toBeInTheDocument()
    expect(screen.getByText('Sign in')).toBeInTheDocument()
  })

  it('calls login on submit', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><LoginPage /></MemoryRouter>)
    await user.type(screen.getByPlaceholderText('you@example.com'), 'test@example.com')
    await user.type(screen.getByPlaceholderText('••••••••'), 'password123')
    await user.click(screen.getByText('Sign in'))
    await waitFor(() => expect(mockAuth.login).toHaveBeenCalledWith('test@example.com', 'password123'))
  })

  it('shows loading state', () => {
    vi.mocked(useAuthStore).mockReturnValue({ ...mockAuth, isLoading: true })
    render(<MemoryRouter><LoginPage /></MemoryRouter>)
    expect(screen.getByText('Signing in...')).toBeInTheDocument()
  })
})

describe('RegisterPage', () => {
  it('renders register form', () => {
    render(<MemoryRouter><RegisterPage /></MemoryRouter>)
    expect(screen.getByPlaceholderText('Alex Kim')).toBeInTheDocument()
    expect(screen.getByText('Create account')).toBeInTheDocument()
  })

  it('calls register with all fields', async () => {
    const user = userEvent.setup()
    render(<MemoryRouter><RegisterPage /></MemoryRouter>)
    await user.type(screen.getByPlaceholderText('Alex Kim'), 'Test User')
    await user.type(screen.getByPlaceholderText('alexkim'), 'testuser')
    await user.type(screen.getByPlaceholderText('you@example.com'), 'test@example.com')
    await user.type(screen.getByPlaceholderText('8+ characters'), 'password123')
    await user.click(screen.getByText('Create account'))
    await waitFor(() => expect(mockAuth.register).toHaveBeenCalledWith({
      full_name: 'Test User',
      username: 'testuser',
      email: 'test@example.com',
      password: 'password123',
    }))
  })
})
