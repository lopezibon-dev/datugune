import { useState } from 'react'
import { Alert, Button, Container, Form } from 'react-bootstrap'
import { useTranslation } from 'react-i18next'
import { Navigate, useLocation } from 'react-router'
import { useSaioa } from '../hooks/useSaioa.jsx'

export default function SaioaHasiPage() {
  const { t } = useTranslation()
  const { irekita, galduta, hasi } = useSaioa()
  const kokapena = useLocation()
  const [errorea, setErrorea] = useState(null)
  const [bidaltzen, setBidaltzen] = useState(false)

  if (irekita) return <Navigate to={kokapena.state?.nondik ?? '/'} replace />

  async function bidali(gertaera) {
    gertaera.preventDefault()
    const eremuak = new FormData(gertaera.currentTarget)
    setErrorea(null)
    setBidaltzen(true)
    try {
      await hasi(eremuak.get('emaila').trim(), eremuak.get('pasahitza'))
    } catch (e) {
      setErrorea(e.egoera === 400 ? 'saioa.datuOkerrak' : 'erroreak.konexioa')
      setBidaltzen(false)
    }
  }

  return (
    <Container as="main" className="py-5" style={{ maxWidth: '26rem' }}>
      <h1>DatuGune</h1>
      <p>{t('goiburua')}</p>
      {galduta && !errorea && <Alert variant="warning">{t('saioa.galduta')}</Alert>}
      {errorea && <Alert variant="danger">{t(errorea)}</Alert>}
      <Form onSubmit={bidali}>
        <Form.Group className="mb-3" controlId="emaila">
          <Form.Label>{t('saioa.emaila')}</Form.Label>
          {/* type="text": administratzailearen erabiltzaile-izena ez da zertan emaila izan */}
          <Form.Control name="emaila" autoComplete="username" autoCapitalize="none" required />
        </Form.Group>
        <Form.Group className="mb-3" controlId="pasahitza">
          <Form.Label>{t('saioa.pasahitza')}</Form.Label>
          <Form.Control
            name="pasahitza"
            type="password"
            autoComplete="current-password"
            required
          />
        </Form.Group>
        <Button type="submit" disabled={bidaltzen}>
          {t('saioa.hasi')}
        </Button>
      </Form>
    </Container>
  )
}
