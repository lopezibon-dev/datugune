import { useTranslation } from 'react-i18next'
import { useKatalogoa } from '../hooks/useKatalogoa.js'

// Behin-behineko orria: APIak tokenarekin erantzuten duela egiaztatzeko
export default function HasieraPage() {
  const { t } = useTranslation()
  const { kontzeptuak, errorea } = useKatalogoa()

  return (
    <>
      <h1>{t('hasiera.izenburua')}</h1>
      {errorea && <p role="alert">{t('erroreak.konexioa')}</p>}
      {!errorea && !kontzeptuak && <p>{t('kargatzen')}</p>}
      {kontzeptuak && (
        <p>
          {t('hasiera.katalogoa', {
            kopurua: kontzeptuak.flatMap((kontzeptua) => kontzeptua.adierazleak).length,
          })}
        </p>
      )}
    </>
  )
}
