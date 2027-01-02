// Saioaren tokena non gordetzen den. sessionStorage: orria birkargatzean mantentzen da,
// eta fitxa ixtean ezabatzen da (tokenak ez dira iraungitzen).
const GAKOA = 'datugune_tokena'

export const tokenaLortu = () => sessionStorage.getItem(GAKOA)
export const tokenaGorde = (tokena) => sessionStorage.setItem(GAKOA, tokena)
export const tokenaEzabatu = () => sessionStorage.removeItem(GAKOA)
