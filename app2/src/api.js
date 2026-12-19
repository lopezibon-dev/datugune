// app1-en REST APIrako deiak (osagaietatik bereizita)

export function osasunaLortu() {
  return fetch('/api/osasuna/').then((erantzuna) => erantzuna.json())
}
