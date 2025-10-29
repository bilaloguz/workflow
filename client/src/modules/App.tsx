import { Routes, Route, Navigate, Link, useLocation } from 'react-router-dom'
import { Container, Nav, Navbar } from 'react-bootstrap'
import LoginPage from './auth/LoginPage'
import UsersPage from './users/UsersPage'
import WorkflowsPage from './workflows/WorkflowsPage'
import LogsPage from './logs/LogsPage'
import { AuthProvider, useAuth } from './auth/AuthContext'

function PrivateRoute({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAuth()
  return isAuthenticated ? children : <Navigate to="/login" replace />
}

function AppContent() {
  const { isAuthenticated } = useAuth()
  const location = useLocation()
  const isLoginPage = location.pathname === '/login'

  return (
    <>
      {!isLoginPage && (
        <Navbar bg="dark" data-bs-theme="dark" expand="lg" className="mb-4">
          <Container>
            <Navbar.Brand as={Link} to="/">
              <img src="/logo.svg" alt="Pamir" height="40" className="me-2 navbar-brand-logo" />
              Pamir
            </Navbar.Brand>
            <Navbar.Toggle aria-controls="main-nav" />
            <Navbar.Collapse id="main-nav">
              <Nav className="me-auto">
                <Nav.Link as={Link} to="/users">Users</Nav.Link>
                <Nav.Link as={Link} to="/workflows">Workflows</Nav.Link>
                <Nav.Link as={Link} to="/logs">Logs</Nav.Link>
              </Nav>
            </Navbar.Collapse>
          </Container>
        </Navbar>
      )}
      <Container className="pb-5">
        <Routes>
          <Route path="/" element={<Navigate to="/workflows" replace />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/users" element={<PrivateRoute><UsersPage /></PrivateRoute>} />
          <Route path="/workflows" element={<PrivateRoute><WorkflowsPage /></PrivateRoute>} />
          <Route path="/logs" element={<PrivateRoute><LogsPage /></PrivateRoute>} />
        </Routes>
      </Container>
    </>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  )
}


