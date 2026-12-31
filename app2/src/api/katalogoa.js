import { deitu } from './client.js'

/** Kontzeptuen zerrenda, bakoitza bere adierazleekin. */
export async function katalogoaLortu() {
  const { kontzeptuak } = await deitu('katalogoa/')
  return kontzeptuak
}
