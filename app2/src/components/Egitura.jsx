import { Button, Container, Nav, Navbar } from 'react-bootstrap'
import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router'
import { useSaioa } from '../hooks/useSaioa.jsx'

/** Saioa irekita dagoenean orri guztiek partekatzen dutena: goiburua, menua eta edukia. */
export default function Egitura() {
  const { t } = useTranslation()
  const { itxi } = useSaioa()

  return (
    <>
      <Navbar as="header" className="border-bottom">
        <Container className="flex-wrap">
          <Navbar.Brand as={NavLink} to="/">
            DatuGune
          </Navbar.Brand>
          <Nav as="nav" aria-label={t('menua.izena')} className="me-auto">
            <Nav.Link as={NavLink} to="/" end>
              {t('menua.hasiera')}
            </Nav.Link>
            <Nav.Link as={NavLink} to="/datuei-buruz">
              {t('menua.datueiBuruz')}
            </Nav.Link>
          </Nav>
          <Button variant="outline-secondary" size="sm" onClick={itxi}>
            {t('menua.saioaItxi')}
          </Button>
        </Container>
      </Navbar>
      <Container as="main" className="py-4">
        <Outlet />
      </Container>
    </>
  )
}
