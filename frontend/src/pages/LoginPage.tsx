import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { Leaf, Truck, Package } from 'lucide-react'
import { z } from 'zod'
import { useAuth } from '../features/auth/AuthContext'
import { getApiError } from '../lib/api'

const schema = z.object({
  email: z.string().email('Email inválido'),
  password: z.string().min(1, 'Contraseña requerida'),
})

type FormValues = z.infer<typeof schema>

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const { register, handleSubmit, formState: { errors, isSubmitting }, setError } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: '', password: '' },
  })

  const onSubmit = async (values: FormValues) => {
    try {
      await login(values.email, values.password)
      navigate('/')
    } catch (err) {
      setError('root', { message: getApiError(err) })
    }
  }

  return (
    <div className="min-h-screen bg-[var(--bg)] px-4 py-8">
      <div className="mx-auto grid max-w-5xl gap-6 lg:grid-cols-2 lg:items-center">
        <div className="rounded-3xl bg-[var(--primary)] p-8 text-white shadow-sm">
          <div className="flex items-center gap-2 font-semibold"><Leaf className="h-5 w-5" /> EnRuta</div>
          <h1 className="mt-6 text-3xl font-semibold leading-tight">Coordinación logística rural, sencilla y cercana.</h1>
          <p className="mt-4 max-w-md text-sm text-white/85">Conecta quienes necesitan transportar productos con quienes tienen capacidad disponible. Sin complicaciones técnicas.</p>
          <div className="mt-8 space-y-3 text-sm">
            <div className="flex items-center gap-3 rounded-2xl bg-white/10 p-3"><Package className="h-5 w-5" /> Publica lo que necesitas transportar.</div>
            <div className="flex items-center gap-3 rounded-2xl bg-white/10 p-3"><Truck className="h-5 w-5" /> Ofrece tu capacidad de transporte.</div>
          </div>
        </div>
        <div className="rounded-3xl border border-[var(--border)] bg-white p-8 shadow-sm">
          <h2 className="text-2xl font-semibold">Iniciar sesión</h2>
          <p className="mt-1 text-sm text-[var(--muted)]">Accede a tu espacio en EnRuta.</p>
          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <label className="block text-sm">
              <span className="mb-1 block text-[var(--muted)]">Email</span>
              <input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" type="email" {...register('email')} />
              {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-[var(--muted)]">Contraseña</span>
              <input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" type="password" {...register('password')} />
              {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
            </label>
            {errors.root?.message && <div className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{errors.root.message}</div>}
            <button disabled={isSubmitting} className="w-full rounded-xl bg-[var(--primary)] px-4 py-2.5 font-medium text-white hover:bg-[var(--primary-dark)] disabled:opacity-60">
              {isSubmitting ? 'Entrando...' : 'Entrar'}
            </button>
          </form>
          <p className="mt-4 text-sm text-[var(--muted)]">¿No tienes cuenta? <Link to="/register" className="font-medium text-[var(--primary)] underline">Crear cuenta</Link></p>
        </div>
      </div>
    </div>
  )
}
