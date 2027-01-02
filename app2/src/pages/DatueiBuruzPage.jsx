import { useTranslation } from 'react-i18next'

// Testu finkoa, APIrik gabe. Atal bat gehitzeko: gakoa hemen eta testua i18n/eu.json-en
const ATALAK = [
  'iturriak',
  'maiztasuna',
  'inflazioa',
  'langabezia',
  'etxebizitza',
  'kalkulatuak',
  'eraldaketak',
  'alderaketak',
  'hutsuneak',
  'txatbota',
]

export default function DatueiBuruzPage() {
  const { t } = useTranslation()

  return (
    <article>
      <h1>{t('datueiBuruz.izenburua')}</h1>
      <p>{t('datueiBuruz.sarrera')}</p>
      {ATALAK.map((atala) => (
        <section key={atala} className="mt-4">
          <h2 className="h4">{t(`datueiBuruz.${atala}.izenburua`)}</h2>
          {t(`datueiBuruz.${atala}.paragrafoak`, { returnObjects: true }).map((paragrafoa) => (
            <p key={paragrafoa}>{paragrafoa}</p>
          ))}
        </section>
      ))}
    </article>
  )
}
