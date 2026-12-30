import { createContext, useContext, useEffect, useState } from 'react'
import { saioaGaltzeanDeitu } from '../api/client.js'
import * as api from '../api/saioa.js'
import { tokenaEzabatu, tokenaGorde, tokenaLortu } from '../api/tokena.js'

const SaioaContext = createContext(null)

/** Saioaren egoera aplikazio osoari ematen dio. */
export function SaioaProvider({ children }) {
  const [irekita, setIrekita] = useState(() => tokenaLortu() !== null)
  // Egia, APIak tokena onartu ez duelako itxi bada saioa (ez ikasleak itxi duelako)
  const [galduta, setGalduta] = useState(false)

  useEffect(() => {
    saioaGaltzeanDeitu(() => {
      setIrekita(false)
      setGalduta(true)
    })
    return () => saioaGaltzeanDeitu(null)
  }, [])

  async function hasi(emaila, pasahitza) {
    tokenaGorde(await api.saioaHasi(emaila, pasahitza))
    setGalduta(false)
    setIrekita(true)
  }

  function itxi() {
    tokenaEzabatu()
    setGalduta(false)
    setIrekita(false)
  }

  return <SaioaContext value={{ irekita, galduta, hasi, itxi }}>{children}</SaioaContext>
}

export const useSaioa = () => useContext(SaioaContext)
