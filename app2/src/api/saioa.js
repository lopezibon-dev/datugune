import { deitu } from './client.js'

/** Erabiltzailearen tokena itzultzen du. Datuak okerrak badira edo kontua desaktibatuta badago, 400. */
export async function saioaHasi(emaila, pasahitza) {
  const { token } = await deitu('saioa-hasi/', {
    metodoa: 'POST',
    gorputza: { username: emaila, password: pasahitza },
    tokenarekin: false,
  })
  return token
}
