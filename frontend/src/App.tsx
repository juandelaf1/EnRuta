import { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider } from './features/auth/AuthContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { AppLayout } from './components/AppLayout'
import { LoginPage } from './pages/LoginPage'
import { RegisterPage } from './pages/RegisterPage'
import { DashboardPage } from './pages/DashboardPage'
import { OfertasPage } from './pages/OfertasPage'
import { DemandasPage } from './pages/DemandasPage'
import { MatchesPage } from './pages/MatchesPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { OfertaDetailPage } from './pages/OfertaDetailPage'
import { DemandaDetailPage } from './pages/DemandaDetailPage'
import { OperacionesPage } from './pages/OperacionesPage'

const MapPage = lazy(() => import('./pages/MapPage').then((m) => ({ default: m.MapPage })))

const queryClient = new QueryClient()

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route element={<ProtectedRoute />}>
              <Route element={<AppLayout />}>
                <Route index element={<DashboardPage />} />
                <Route path="ofertas" element={<OfertasPage />} />
                <Route path="ofertas/:id" element={<OfertaDetailPage />} />
                <Route path="demandas" element={<DemandasPage />} />
                <Route path="demandas/:id" element={<DemandaDetailPage />} />
                <Route path="matches" element={<MatchesPage />} />
                <Route path="analitica" element={<AnalyticsPage />} />
                <Route path="operaciones" element={<OperacionesPage />} />
                <Route path="mapa" element={<Suspense fallback={<div className="p-4 text-sm text-[var(--muted)]">Cargando mapa...</div>}><MapPage /></Suspense>} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  )
}