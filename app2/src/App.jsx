import { useEffect, useState } from 'react'
import { osasunaLortu } from './api.js'

// Behin-behineko orria: app2 martxan dagoela eta app1-ekin hitz egiten duela egiaztatzeko
export default function App() {
  const [osasuna, setOsasuna] = useState(null)
  const [errorea, setErrorea] = useState(false)

  useEffect(() => {
    osasunaLortu()
      .then(setOsasuna)
      .catch(() => setErrorea(true))
  }, [])

  return (
    <main>
      <h1>DatuGune</h1>
      <p>Datu sozioekonomikoak, toki bakarrean.</p>
      {errorea && <p>Ezin da APIarekin konektatu.</p>}
      {osasuna && (
        <p>
          APIa: {osasuna.egoera} · Datu-basea: {osasuna.datu_basea}
        </p>
      )}
    </main>
  )
}
