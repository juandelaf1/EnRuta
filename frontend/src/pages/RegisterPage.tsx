import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { Leaf } from 'lucide-react'
import { z } from 'zod'
import { useAuth } from '../features/auth/AuthContext'
import { getApiError } from '../lib/api'

const schema = z.object({
  nombre: z.string().min(1, 'Nombre requerido').max(120),
  email: z.string().email('Email inválido'),
  password: z.string().min(8, 'Mínimo 8 caracteres').max(128),
  telefono: z.string().max(40).optional().or(z.literal('')),
  tipo: z.enum(['productor', 'transportista', 'ambos']),
  provincia_id: z.number().int().min(0),
})

type FormValues = z.infer<typeof schema>

export function RegisterPage() {
  const { register: registerUser } = useAuth()
  const navigate = useNavigate()
  const { register, handleSubmit, formState: { errors, isSubmitting }, setError } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { nombre: '', email: '', password: '', telefono: '', tipo: 'productor', provincia_id: 0 },
  })

  const onSubmit = async (values: FormValues) => {
    try {
      await registerUser({ ...values, telefono: values.telefono || '' })
      navigate('/')
    } catch (err) {
      setError('root', { message: getApiError(err) })
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[var(--bg)] px-4 py-8">
      <div className="w-full max-w-lg rounded-3xl border border-[var(--border)] bg-white p-8 shadow-sm">
        <div className="mb-6 flex items-center gap-2 font-semibold text-[var(--primary-dark)]"><span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--primary)] text-white"><Leaf className="h-4 w-4" /></span> EnRuta</div>
        <h1 className="text-2xl font-semibold">Crear cuenta</h1>
        <p className="mt-1 text-sm text-[var(--muted)]">Elige tu perfil para empezar. Puedes cambiarlo más adelante si ofreces y necesitas transporte.</p>
        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 grid gap-4 sm:grid-cols-2">
          <label className="text-sm sm:col-span-2"><span className="mb-1 block text-[var(--muted)]">Nombre</span><input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" {...register('nombre')} />{errors.nombre && <p className="mt-1 text-xs text-red-600">{errors.nombre.message}</p>}</label>
          <label className="text-sm sm:col-span-2"><span className="mb-1 block text-[var(--muted)]">Email</span><input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" type="email" {...register('email')} />{errors.email && <p className="mt-1 text-xs text-red-600">{errors.email.message}</p>}</label>
          <label className="text-sm"><span className="mb-1 block text-[var(--muted)]">Contraseña</span><input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" type="password" {...register('password')} />{errors.password && <p className="mt-1 text-xs text-red-600">{errors.password.message}</p>}</label>
          <label className="text-sm"><span className="mb-1 block text-[var(--muted)]">Teléfono (opcional)</span><input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" {...register('telefono')} /></label>
          <label className="text-sm"><span className="mb-1 block text-[var(--muted)]">Quiero usar EnRuta como</span>
            <select className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" {...register('tipo')}>
              <option value="productor">Productor / necesito transportar</option>
              <option value="transportista">Transportista / tengo capacidad</option>
              <option value="ambos">Ambos</option>
            </select>
          </label>
          <label className="text-sm"><span className="mb-1 block text-[var(--muted)]">Provincia ID</span><input className="w-full rounded-xl border border-[var(--border)] px-3 py-2.5" type="number" min={0} {...register('provincia_id', { valueAsNumber: true })} />{errors.provincia_id && <p className="mt-1 text-xs text-red-600">{errors.provincia_id.message}</p>}</label>
          {errors.root?.message && <div className="rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700 sm:col-span-2">{errors.root.message}</div>}
          <button disabled={isSubmitting} className="rounded-xl bg-[var(--primary)] px-4 py-2.5 font-medium text-white hover:bg-[var(--primary-dark)] disabled:opacity-60 sm:col-span-2">{isSubmitting ? 'Creando cuenta...' : 'Crear cuenta'}</button>
        </form>
        <p className="mt-4 text-sm text-[var(--muted)]">¿Ya tienes cuenta? <Link to="/login" className="font-medium text-[var(--primary)] underline">Inicia sesión</Link></p>
      </div>
    </div>
  )
}
