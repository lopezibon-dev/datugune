import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ApiErrorea, deitu, KONEXIORIK_EZ, saioaGaltzeanDeitu } from './client.js'
import { saioaHasi } from './saioa.js'
import { tokenaGorde, tokenaLortu } from './tokena.js'

const erantzun = (egoera, datuak) => new Response(JSON.stringify(datuak), { status: egoera })

beforeEach(() => {
  // Nabigatzailerik eta sarerik gabe: sessionStorage eta fetch faltsuak
  const biltegia = new Map()
  vi.stubGlobal('sessionStorage', {
    getItem: (gakoa) => biltegia.get(gakoa) ?? null,
    setItem: (gakoa, balioa) => biltegia.set(gakoa, balioa),
    removeItem: (gakoa) => biltegia.delete(gakoa),
  })
  vi.stubGlobal('fetch', vi.fn())
})

afterEach(() => {
  saioaGaltzeanDeitu(null)
  vi.unstubAllGlobals()
})

test('tokena eta parametroak bidaltzen ditu, eta JSONa itzultzen du', async () => {
  tokenaGorde('abc')
  fetch.mockResolvedValue(erantzun(200, { datuak: [] }))

  const emaitza = await deitu('balioak/', { parametroak: { adierazlea: 'kpi', lurraldeak: 'ES,ES21' } })

  const [url, aukerak] = fetch.mock.calls[0]
  expect(url).toBe('/api/balioak/?adierazlea=kpi&lurraldeak=ES%2CES21')
  expect(aukerak.headers.Authorization).toBe('Token abc')
  expect(emaitza).toEqual({ datuak: [] })
})

test('saioa hastean, emaila eta pasahitza JSON gisa doaz, tokenik gabe', async () => {
  tokenaGorde('zaharra')
  fetch.mockResolvedValue(erantzun(200, { token: 'berria' }))

  expect(await saioaHasi('ane@adibidea.eus', 'gakoa')).toBe('berria')

  const [url, aukerak] = fetch.mock.calls[0]
  expect(url).toBe('/api/saioa-hasi/')
  expect(aukerak.method).toBe('POST')
  expect(aukerak.headers.Authorization).toBeUndefined()
  expect(JSON.parse(aukerak.body)).toEqual({ username: 'ane@adibidea.eus', password: 'gakoa' })
})

test('401: tokena ezabatzen du eta saioa galdu dela jakinarazten du', async () => {
  const galtzean = vi.fn()
  saioaGaltzeanDeitu(galtzean)
  tokenaGorde('zaharra')
  fetch.mockResolvedValue(erantzun(401, { detail: 'Invalid token.' }))

  await expect(deitu('katalogoa/')).rejects.toMatchObject({ egoera: 401 })

  expect(tokenaLortu()).toBeNull()
  expect(galtzean).toHaveBeenCalledOnce()
})

test('401 atzeratu batek ez du bitartean hasitako saio berria ixten', async () => {
  const galtzean = vi.fn()
  saioaGaltzeanDeitu(galtzean)
  tokenaGorde('zaharra')
  fetch.mockImplementation(async () => {
    tokenaGorde('berria')
    return erantzun(401, {})
  })

  await expect(deitu('katalogoa/')).rejects.toBeInstanceOf(ApiErrorea)

  expect(tokenaLortu()).toBe('berria')
  expect(galtzean).not.toHaveBeenCalled()
})

test.each([400, 429, 503])('%i: egoera eta APIaren datuak ematen ditu, eta saioa mantentzen du', async (egoera) => {
  tokenaGorde('abc')
  fetch.mockResolvedValue(erantzun(egoera, { detail: 'mezua' }))

  await expect(deitu('txat/')).rejects.toMatchObject({ egoera, datuak: { detail: 'mezua' } })
  expect(tokenaLortu()).toBe('abc')
})

test('JSONa ez den errore bat (proxy-arena) ere ApiErrorea da', async () => {
  fetch.mockResolvedValue(new Response('<html></html>', { status: 502 }))
  await expect(deitu('katalogoa/')).rejects.toMatchObject({ egoera: 502, datuak: null })
})

test('sarerik gabe, KONEXIORIK_EZ', async () => {
  fetch.mockRejectedValue(new TypeError('Failed to fetch'))
  await expect(deitu('katalogoa/')).rejects.toMatchObject({ egoera: KONEXIORIK_EZ })
})
