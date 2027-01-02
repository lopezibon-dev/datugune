import { Navigate, Outlet, useLocation } from 'react-router'
import { useSaioa } from '../hooks/useSaioa.jsx'

/** Barruko ibilbideak saioa irekita bakarrik; bestela, saio-hasierara. */
export default function BabestutakoIbilbidea() {
  const { irekita } = useSaioa()
  const kokapena = useLocation()

  if (!irekita) return <Navigate to="/saioa-hasi" replace state={{ nondik: kokapena.pathname }} />
  return <Outlet />
}
