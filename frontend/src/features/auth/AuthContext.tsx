/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../../lib/api'
import type { TokenResponse, User } from '../../types'

interface AuthContextValue {
  user: User | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (data: { email: string; password: string; nombre: string; tipo: string; telefono?: string; provincia_id?: number }) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('enruta_token'))
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      if (!token) {
        setLoading(false)
        return
      }
      try {
        const { data } = await api.get<User>('/auth/me')
        setUser(data)
      } catch {
        localStorage.removeItem('enruta_token')
        setToken(null)
        setUser(null)
      } finally {
        setLoading(false)
      }
    }
    void load()
  }, [token])

  const login = async (email: string, password: string) => {
    const { data } = await api.post<TokenResponse>('/auth/login', { email, password })
    localStorage.setItem('enruta_token', data.access_token)
    setToken(data.access_token)
    setUser(data.user)
  }

  const register = async (payload: { email: string; password: string; nombre: string; tipo: string; telefono?: string; provincia_id?: number }) => {
    const { data } = await api.post<TokenResponse>('/auth/register', payload)
    localStorage.setItem('enruta_token', data.access_token)
    setToken(data.access_token)
    setUser(data.user)
  }

  const logout = () => {
    void api.post('/auth/logout').catch(() => undefined)
    localStorage.removeItem('enruta_token')
    setToken(null)
    setUser(null)
  }

  const value = useMemo(() => ({ user, token, loading, login, register, logout }), [user, token, loading])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}