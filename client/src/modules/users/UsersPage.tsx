import { useEffect, useMemo, useState } from 'react'
import { Button, Card, Col, Dropdown, Form, Modal, Row, Table } from 'react-bootstrap'
import { api } from '../../shared/api'
import { useAuth } from '../auth/AuthContext'

type Role = 'user' | 'admin'
type User = { id: number; username: string; email: string; role: Role }

export default function UsersPage() {
  const { user: currentUser, logout } = useAuth()
  const [users, setUsers] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showModal, setShowModal] = useState(false)
  const [editing, setEditing] = useState<User | null>(null)
  const [form, setForm] = useState<{ username: string; email: string; role: Role; password?: string }>({ username: '', email: '', role: 'user' })
  const [showPasswordModal, setShowPasswordModal] = useState(false)
  const [passwordForm, setPasswordForm] = useState<{ currentPassword: string; newPassword: string; confirmPassword: string }>({ currentPassword: '', newPassword: '', confirmPassword: '' })
  const [passwordError, setPasswordError] = useState<string | null>(null)

  const isAdmin = useMemo(() => currentUser?.role === 'admin', [currentUser])

  useEffect(() => {
    load()
  }, [])

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const { data } = await api.get<User[]>('/users')
      setUsers(data)
    } catch (e: any) {
      if (e?.response?.status === 403) setError('Admin privileges required to view users.')
      else setError('Failed to load users')
    } finally {
      setLoading(false)
    }
  }

  function openCreate() {
    setEditing(null)
    setForm({ username: '', email: '', role: 'user', password: '' })
    setShowModal(true)
  }
  function openEdit(u: User) {
    setEditing(u)
    setForm({ username: u.username, email: u.email, role: u.role, password: '' })
    setShowModal(true)
  }

  function openPasswordChange() {
    setPasswordForm({ currentPassword: '', newPassword: '', confirmPassword: '' })
    setPasswordError(null)
    setShowPasswordModal(true)
  }

  async function changePassword() {
    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setPasswordError('New passwords do not match')
      return
    }
    if (passwordForm.newPassword.length < 6) {
      setPasswordError('Password must be at least 6 characters')
      return
    }
    try {
      await api.put('/users/me/password', {
        current_password: passwordForm.currentPassword,
        new_password: passwordForm.newPassword
      })
      setShowPasswordModal(false)
      setPasswordForm({ currentPassword: '', newPassword: '', confirmPassword: '' })
      setPasswordError(null)
    } catch (e: any) {
      setPasswordError(e?.response?.data?.detail || 'Failed to change password')
    }
  }

  async function save() {
    if (editing) {
      await api.put(`/users/${editing.id}`, form)
    } else {
      await api.post('/users', form)
    }
    setShowModal(false)
    await load()
  }

  async function remove(u: User) {
    if (!confirm(`Delete ${u.username}?`)) return
    await api.delete(`/users/${u.id}`)
    await load()
  }

  return (
    <div className="d-grid gap-3">
      <div className="d-flex align-items-center gap-2">
        <h2 className="m-0 flex-grow-1">Users</h2>
        <Dropdown>
          <Dropdown.Toggle variant="outline-light">{currentUser?.username}</Dropdown.Toggle>
          <Dropdown.Menu align="end">
            <Dropdown.Item onClick={openPasswordChange}>Change Password</Dropdown.Item>
            <Dropdown.Item onClick={logout}>Logout</Dropdown.Item>
          </Dropdown.Menu>
        </Dropdown>
        {isAdmin && <Button onClick={openCreate}>New User</Button>}
      </div>

      <Card className="p-3">
        {loading ? (
          <div>Loading…</div>
        ) : error ? (
          <div className="text-danger">{error}</div>
        ) : (
          <Table variant="dark" striped hover responsive className="mb-0 align-middle">
            <thead>
              <tr>
                <th>ID</th>
                <th>Username</th>
                <th>Email</th>
                <th>Role</th>
                <th style={{ width: 140 }}></th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id}>
                  <td>{u.id}</td>
                  <td>{u.username}</td>
                  <td>{u.email}</td>
                  <td><span className={`badge text-bg-${u.role === 'admin' ? 'primary' : 'secondary'}`}>{u.role}</span></td>
                  <td className="text-end">
                    {isAdmin && (
                      <div className="d-flex gap-2 justify-content-end">
                        <Button size="sm" variant="outline-light" onClick={() => openEdit(u)}>Edit</Button>
                        <Button size="sm" variant="outline-danger" onClick={() => remove(u)}>Delete</Button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Modal show={showModal} onHide={() => setShowModal(false)} centered data-bs-theme="dark">
        <Modal.Header closeButton className="bg-dark text-light border-secondary">
          <Modal.Title>{editing ? 'Edit User' : 'New User'}</Modal.Title>
        </Modal.Header>
        <Modal.Body className="bg-dark text-light">
          <Row className="g-3">
            <Col md={6}>
              <Form.Group>
                <Form.Label>Username</Form.Label>
                <Form.Control value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} />
              </Form.Group>
            </Col>
            <Col md={6}>
              <Form.Group>
                <Form.Label>Email</Form.Label>
                <Form.Control type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
              </Form.Group>
            </Col>
            <Col md={6}>
              <Form.Group>
                <Form.Label>Role</Form.Label>
                <Form.Select value={form.role} onChange={e => setForm({ ...form, role: e.target.value as Role })}>
                  <option value="user">user</option>
                  <option value="admin">admin</option>
                </Form.Select>
              </Form.Group>
            </Col>
            {!editing && (
              <Col md={6}>
                <Form.Group>
                  <Form.Label>Password</Form.Label>
                  <Form.Control type="password" value={form.password ?? ''} onChange={e => setForm({ ...form, password: e.target.value })} />
                </Form.Group>
              </Col>
            )}
            {editing && (
              <Col md={6}>
                <Form.Group>
                  <Form.Label>Password</Form.Label>
                  <Form.Control type="password" value={form.password ?? ''} onChange={e => setForm({ ...form, password: e.target.value })} placeholder="Enter new password" />
                </Form.Group>
              </Col>
            )}
          </Row>
        </Modal.Body>
        <Modal.Footer className="bg-dark border-secondary">
          <Button variant="secondary" onClick={() => setShowModal(false)}>Cancel</Button>
          <Button onClick={save}>Save</Button>
        </Modal.Footer>
      </Modal>

      {/* Change Password Modal */}
      <Modal show={showPasswordModal} onHide={() => setShowPasswordModal(false)} centered data-bs-theme="dark">
        <Modal.Header closeButton className="bg-dark text-light border-secondary">
          <Modal.Title>Change Password</Modal.Title>
        </Modal.Header>
        <Modal.Body className="bg-dark text-light">
          <Form>
            <Form.Group className="mb-3">
              <Form.Label>Current Password</Form.Label>
              <Form.Control 
                type="password" 
                value={passwordForm.currentPassword} 
                onChange={e => setPasswordForm({ ...passwordForm, currentPassword: e.target.value })} 
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>New Password</Form.Label>
              <Form.Control 
                type="password" 
                value={passwordForm.newPassword} 
                onChange={e => setPasswordForm({ ...passwordForm, newPassword: e.target.value })} 
              />
            </Form.Group>
            <Form.Group className="mb-3">
              <Form.Label>Confirm New Password</Form.Label>
              <Form.Control 
                type="password" 
                value={passwordForm.confirmPassword} 
                onChange={e => setPasswordForm({ ...passwordForm, confirmPassword: e.target.value })} 
              />
            </Form.Group>
            {passwordError && <div className="text-danger mb-3">{passwordError}</div>}
          </Form>
        </Modal.Body>
        <Modal.Footer className="bg-dark border-secondary">
          <Button variant="secondary" onClick={() => setShowPasswordModal(false)}>Cancel</Button>
          <Button onClick={changePassword}>Change Password</Button>
        </Modal.Footer>
      </Modal>
    </div>
  )
}


