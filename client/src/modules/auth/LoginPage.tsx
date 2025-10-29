import { useState } from 'react'
import { Card, Button, Form, Row, Col, Alert } from 'react-bootstrap'
import { useNavigate } from 'react-router-dom'
import { useAuth } from './AuthContext'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login(username, password)
      navigate('/users')
    } catch (err) {
      setError('Invalid credentials')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="d-flex align-items-center justify-content-center" style={{ minHeight: '100vh' }}>
      <Row className="justify-content-center w-100">
        <Col md={6} lg={5} xl={4}>
          <Card className="p-4 shadow">
            <div className="text-center mb-4">
              <img src="/logo.svg" alt="Pamir" height="50" className="mb-3 login-page-logo" />
              <h3 className="mb-3 text-white">Welcome to Pamir</h3>
              <p className="text-light">Sign in to your account</p>
            </div>
            {error && <Alert variant="danger">{error}</Alert>}
            <Form onSubmit={handleSubmit}>
              <Form.Group className="mb-3">
                <Form.Label className="text-white">Username</Form.Label>
                <Form.Control value={username} onChange={e => setUsername(e.target.value)} autoFocus />
              </Form.Group>
              <Form.Group className="mb-3">
                <Form.Label className="text-white">Password</Form.Label>
                <Form.Control type="password" value={password} onChange={e => setPassword(e.target.value)} />
              </Form.Group>
              <div className="d-grid gap-2">
                <Button type="submit" disabled={loading} size="lg">Log in</Button>
              </div>
            </Form>
          </Card>
        </Col>
      </Row>
    </div>
  )
}


