import { useEffect, useState } from 'react'
import { katalogoaLortu } from '../api/katalogoa.js'

/** Katalogoa behin eskatzen du. `kontzeptuak` null da erantzuna iritsi arte. */
export function useKatalogoa() {
  const [kontzeptuak, setKontzeptuak] = useState(null)
  const [errorea, setErrorea] = useState(false)

  useEffect(() => {
    let indarrean = true
    katalogoaLortu()
      .then((datuak) => indarrean && setKontzeptuak(datuak))
      .catch(() => indarrean && setErrorea(true))
    return () => {
      indarrean = false
    }
  }, [])

  return { kontzeptuak, errorea }
}
