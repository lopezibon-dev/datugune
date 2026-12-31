// app1-en REST APIrako sarbide bakarra: URLa, tokena, JSONa eta erroreak.
import { tokenaEzabatu, tokenaLortu } from './tokena.js'

// Erantzunik jaso ez denean (sarerik ez, zerbitzaria itzalita)
export const KONEXIORIK_EZ = 0

/** APIaren errorea. `egoera` HTTP kodea da (400, 401, 429, 503...) edo KONEXIORIK_EZ. */
export class ApiErrorea extends Error {
  constructor(egoera, datuak = null) {
    super(`APIaren errorea: ${egoera}`)
    this.name = 'ApiErrorea'
    this.egoera = egoera
    this.datuak = datuak
  }
}

let saioaGaltzean = null

/** APIak tokena onartzen ez duenean (401) deituko den funtzioa. */
export function saioaGaltzeanDeitu(funtzioa) {
  saioaGaltzean = funtzioa
}

/**
 * APIari deitu eta JSONa itzuli; zerbait gaizki badoa, ApiErrorea bota.
 * `parametroak` URLan doaz, eta `gorputza` JSON gisa. Adibidez: deitu('katalogoa/')
 */
export async function deitu(
  bidea,
  { metodoa = 'GET', parametroak, gorputza, tokenarekin = true } = {},
) {
  const tokena = tokenarekin ? tokenaLortu() : null
  const goiburuak = {}
  if (tokena) goiburuak.Authorization = `Token ${tokena}`
  if (gorputza) goiburuak['Content-Type'] = 'application/json'

  const kontsulta = parametroak ? `?${new URLSearchParams(parametroak)}` : ''

  let erantzuna
  try {
    erantzuna = await fetch(`/api/${bidea}${kontsulta}`, {
      method: metodoa,
      headers: goiburuak,
      body: gorputza && JSON.stringify(gorputza),
    })
  } catch {
    throw new ApiErrorea(KONEXIORIK_EZ)
  }

  // Proxy-aren erroreak (502...) HTMLan etor daitezke: orduan ez dago JSONik
  const datuak = await erantzuna.json().catch(() => null)
  if (erantzuna.ok) return datuak

  // Eskaera zihoan bitartean beste saio bat hasi bada, ez itxi saio berria
  if (erantzuna.status === 401 && tokena && tokena === tokenaLortu()) {
    tokenaEzabatu()
    saioaGaltzean?.()
  }
  throw new ApiErrorea(erantzuna.status, datuak)
}
