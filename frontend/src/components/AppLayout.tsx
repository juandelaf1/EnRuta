import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Leaf, LogOut, Package, Route, Truck, LayoutDashboard, Map as MapIcon } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'

const navItems = [
  { to: '/', label: 'Resumen', icon: LayoutDashboard },
  { to: '/ofertas', label: 'Ofertas', icon: Truck },
  { to: '/demandas', label: 'Demandas', icon: Package },
  { to: '/matches', label: 'Matches', icon: Route },
  { to: '/mapa', label: 'Mapa', icon: MapIcon },
]

export function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <div className="mx-auto flex min-h-screen max-w-7xl">
        <aside className="hidden w-64 border-r border-[var(--border)] bg-white/80 p-6 md:block">
          <Link to="/" className="flex items-center gap-2 font-semibold text-[var(--primary-dark)]">
            <Leaf className="h-5 w-5" /> EnRuta
          </Link>
          <p className="mt-2 text-xs text-[var(--muted)]">Logística colaborativa rural</p>
          <nav className="mt-8 space-y-1">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${isActive ? 'bg-[var(--surface-muted)] text-[var(--primary-dark)]' : 'text-[var(--muted)] hover:bg-[var(--surface-muted)]'}`
                }
              >
                <Icon className="h-4 w-4" /> {label}
              </NavLink>
            ))}
          </nav>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-[var(--border)] bg-white/80 px-4 py-4 md:px-8">
            <div>
              <div className="text-sm font-medium">{user?.nombre}</div>
              <div className="text-xs text-[var(--muted)]">{user?.email} ? {user?.tipo}</div>
            </div>
            <button
              onClick={() => { logout(); navigate('/login') }}
              className="inline-flex items-center gap-2 rounded-lg border border-[var(--border)] px-3 py-2 text-sm hover:bg-[var(--surface-muted)]"
            >
              <LogOut className="h-4 w-4" /> Salir
            </button>
          </header>
          <nav className="flex gap-1 overflow-x-auto border-b border-[var(--border)] bg-white px-2 py-2 md:hidden">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex shrink-0 items-center gap-1 rounded-lg px-3 py-2 text-xs ${isActive ? 'bg-[var(--surface-muted)] text-[var(--primary-dark)]' : 'text-[var(--muted)]'}`}>
                <Icon className="h-4 w-4" /> {label}
              </NavLink>
            ))}
          </nav>
          <main className="flex-1 p-4 md:p-8">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}