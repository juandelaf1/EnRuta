import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'

export function ProtectedRoute({ roles }: { roles?: string[] }) {
  const { user, loading } = useAuth()
  if (loading) return <div className="p-8 text-sm text-[var(--muted)]">Cargando sesi?n...</div>
  if (!user) return <Navigate to="/login" replace />
  if (roles && roles.length > 0 && !roles.includes(user.tipo) && user.tipo !== 'admin') {
    return <Navigate to="/" replace />
  }
  return <Outlet />
}
