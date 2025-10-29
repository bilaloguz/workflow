import React, { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../../shared/api'

type User = { id: number; username: string; email: string; role: 'user' | 'admin' }

type AuthContextValue = {
  user: User | null
  isAuthenticated: boolean
  token: string | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

function useStoredToken() {
  const [token, setToken] = useState<string | null>(() => {
    const stored = localStorage.getItem('token')
    console.log('Restoring token from localStorage:', stored ? 'found' : 'not found')
    return stored
  })
  
  useEffect(() => {
    if (token) {
      localStorage.setItem('token', token)
      console.log('Token saved to localStorage')
    } else {
      localStorage.removeItem('token')
      console.log('Token removed from localStorage')
    }
  }, [token])
  
  return { token, setToken }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { token, setToken } = useStoredToken()
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    console.log('Auth effect triggered, token:', token ? 'present' : 'missing')
    
    if (!token) { 
      setUser(null)
      setLoading(false)
      return 
    }
    
    console.log('Validating token with /auth/me')
    api.get<User>('/auth/me')
      .then(r => {
        console.log('Token valid, user:', r.data.username)
        setUser(r.data)
      })
      .catch((err) => {
        console.log('Token invalid, error:', err.response?.status)
        setUser(null)
        setToken(null) // Clear invalid token
      })
      .finally(() => setLoading(false))
  }, [token, setToken])

  async function login(username: string, password: string) {
    try {
      console.log('Attempting login for username:', username)
      const body = new URLSearchParams()
      body.set('username', username)
      body.set('password', password)
      
      console.log('Sending login request to /auth/login')
      const { data } = await api.post<{ access_token: string }>('/auth/login', body, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      })
      
      console.log('Login successful, setting token')
      setToken(data.access_token)
      
      // Persist token immediately so interceptors see it
      try { localStorage.setItem('token', data.access_token) } catch {}
      
      // Immediately fetch user to avoid redirect loop where user is null
      try {
        const me = await api.get<User>('/auth/me', {
          headers: { Authorization: `Bearer ${data.access_token}` }
        })
        setUser(me.data)
      } catch (e) {
        // If token is invalid, clear and propagate error
        console.error('Error fetching user after login:', e)
        setToken(null)
        setUser(null)
        throw e
      }
    } catch (error: any) {
      console.error('Login failed:', error)
      console.error('Response status:', error.response?.status)
      console.error('Response data:', error.response?.data)
      console.error('Response headers:', error.response?.headers)
      throw error
    }
  }

  function logout() {
    console.log('Logging out')
    setToken(null)
    setUser(null)
  }

  const value = useMemo<AuthContextValue>(() => ({
    user, isAuthenticated: !!token && !!user, token, login, logout
  }), [user, token])

  if (loading) {
    return <div className="d-flex justify-content-center align-items-center" style={{ height: '100vh' }}>
      <div>Loading...</div>
    </div>
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}


