import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { Leaf } from 'lucide-react'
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
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] px-4">
      <div className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-white p-8 shadow-sm">
        <div className="mb-6 flex items-center gap-2 text-[var(--primary-dark)]"><Leaf className="h-5 w-5" /><span className="font-semibold">EnRuta</span></div>
        <h1 className="text-2xl font-semibold">Iniciar sesión</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Accede a la plataforma logística rural.</p>
        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
          <label className="block text-sm">
            <span className="mb-1 block text-[var(--muted)]">Email</span>
            <input className="w-full rounded-lg border border-[var(--border)] px-3 py-2" type="email" {...register('email')} />
            {errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}
          </label>
          <label className="block text-sm">
            <span className="mb-1 block text-[var(--muted)]">Contraseña</span>
            <input className="w-full rounded-lg border border-[var(--border)] px-3 py-2" type="password" {...register('password')} />
            {errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}
          </label>
          {errors.root?.message && <div className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{errors.root.message}</div>}
          <button disabled={isSubmitting} className="w-full rounded-lg bg-[var(--primary)] px-4 py-2 font-medium text-white hover:bg-[var(--primary-dark)] disabled:opacity-60">
            {isSubmitting ? 'Entrando...' : 'Entrar'}
          </button>
        </form>
        <p className="mt-4 text-sm text-[var(--muted)]">¿No tienes cuenta? <Link to="/register" className="text-[var(--primary-dark)] underline">Regístrate</Link></p>
      </div>
    </div>
  )
}