import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { BarChart3, ClipboardList, Leaf, LogOut, Map as MapIcon, Package, Route, Truck, LayoutDashboard } from 'lucide-react'
import { useAuth } from '../features/auth/AuthContext'
import { DemoBanner } from './DemoBanner'

const navItems = [
  { to: '/', label: 'Inicio', icon: LayoutDashboard },
  { to: '/ofertas', label: 'Capacidad', icon: Truck },
  { to: '/demandas', label: 'Necesidades', icon: Package },
  { to: '/matches', label: 'Coincidencias', icon: Route },
  { to: '/operaciones', label: 'Mis ops', icon: ClipboardList },
  { to: '/mapa', label: 'Mapa', icon: MapIcon },
  { to: '/analitica', label: 'Analítica', icon: BarChart3 },
]

export function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text)]">
      <div className="mx-auto flex min-h-screen max-w-7xl">
        <aside className="hidden w-64 shrink-0 border-r border-[var(--border)] bg-white/85 p-6 backdrop-blur md:block">
          <Link to="/" className="flex items-center gap-2 font-semibold text-[var(--primary-dark)]">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[var(--primary)] text-white"><Leaf className="h-5 w-5" /></span>
            <span className="text-lg tracking-tight">EnRuta</span>
          </Link>
          <p className="mt-2 text-xs text-[var(--muted)]">Movilidad y logística rural</p>
          <nav className="mt-8 space-y-1">
            {navItems.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-[var(--surface-muted)] text-[var(--primary-dark)]' : 'text-[var(--muted)] hover:bg-[var(--surface-soft)] hover:text-[var(--text)]'}`}>
                <Icon className="h-4 w-4" /> {label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-8 rounded-xl bg-[var(--surface-soft)] p-3 text-xs text-[var(--muted)]">
            <div className="font-medium text-[var(--text)]">{user?.nombre}</div>
            <div className="truncate">{user?.email}</div>
            <div className="mt-1 capitalize">{user?.tipo}</div>
          </div>
        </aside>

        <div className="flex min-w-0 flex-1 flex-col pb-20 md:pb-0">
          <header className="sticky top-0 z-20 flex items-center justify-between border-b border-[var(--border)] bg-white/85 px-4 py-3 backdrop-blur md:px-8">
            <div className="flex items-center gap-3">
              <Link to="/" className="flex items-center gap-2 font-semibold text-[var(--primary-dark)] md:hidden">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--primary)] text-white"><Leaf className="h-4 w-4" /></span>
                <span>EnRuta</span>
              </Link>
              <div className="hidden md:block">
                <div className="text-sm font-medium">{user?.nombre}</div>
                <div className="text-xs text-[var(--muted)] capitalize">{user?.tipo} · {user?.email}</div>
              </div>
            </div>
            <button onClick={() => { logout(); navigate('/login') }} className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] px-3 py-2 text-sm text-[var(--muted)] hover:bg-[var(--surface-soft)] hover:text-[var(--text)]">
              <LogOut className="h-4 w-4" /> <span className="hidden sm:inline">Salir</span>
            </button>
          </header>

          <main className="flex-1 p-4 md:p-8">
            <div className="mb-4 md:hidden"><DemoBanner /></div>
            <div className="hidden md:block mb-6"><DemoBanner /></div>
            <Outlet />
          </main>
        </div>
      </div>

      <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-[var(--border)] bg-white/95 px-2 py-2 backdrop-blur md:hidden">
        <div className="mx-auto grid max-w-lg grid-cols-7 gap-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex flex-col items-center gap-1 rounded-xl px-1 py-2 text-[10px] font-medium ${isActive ? 'bg-[var(--surface-muted)] text-[var(--primary-dark)]' : 'text-[var(--muted)]'}`}>
              <Icon className="h-4 w-4" />
              <span>{label}</span>
            </NavLink>
          ))}
        </div>
      </nav>
    </div>
  )
}
