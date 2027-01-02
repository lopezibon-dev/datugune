// Interfazearen testuak. MVPa euskaraz bakarrik; hizkuntza bat gehitzeko, beste JSON bat.
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import eu from './eu.json'

i18n.use(initReactI18next).init({
  resources: { eu: { translation: eu } },
  lng: 'eu',
  // React-ek berak ihes egiten die testuei (XSS)
  interpolation: { escapeValue: false },
})

export default i18n
