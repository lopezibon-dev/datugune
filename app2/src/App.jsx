import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import BabestutakoIbilbidea from './components/BabestutakoIbilbidea.jsx'
import Egitura from './components/Egitura.jsx'
import { SaioaProvider } from './hooks/useSaioa.jsx'
import DatueiBuruzPage from './pages/DatueiBuruzPage.jsx'
import HasieraPage from './pages/HasieraPage.jsx'
import SaioaHasiPage from './pages/SaioaHasiPage.jsx'

export default function App() {
  return (
    <SaioaProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/saioa-hasi" element={<SaioaHasiPage />} />
          <Route element={<BabestutakoIbilbidea />}>
            <Route element={<Egitura />}>
              <Route index element={<HasieraPage />} />
              <Route path="/datuei-buruz" element={<DatueiBuruzPage />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </SaioaProvider>
  )
}
