import { useEffect, useState } from 'react'
import { Card, Table, Button, Form, Modal } from 'react-bootstrap'
import { api } from '../../shared/api'

type Trigger = {
  id: number
  workflow_id: number
  name: string
  type: 'schedule' | 'user' | 'fs'
  enabled: boolean
  config: Record<string, any>
  last_fired_at?: string | null
}

export default function TriggersPage() {
  const [triggers, setTriggers] = useState<Trigger[]>([])
  const [loading, setLoading] = useState(false)
  const [show, setShow] = useState(false)
  const [draft, setDraft] = useState<Partial<Trigger>>({ type: 'schedule', enabled: true, config: {} })

  async function load() {
    setLoading(true)
    try {
      const { data } = await api.get<Trigger[]>('/triggers')
      setTriggers(Array.isArray(data) ? data : [])
    } finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  async function save() {
    if (!draft?.name || !draft?.workflow_id || !draft?.type) return
    await api.post('/triggers', {
      name: draft.name,
      workflow_id: draft.workflow_id,
      type: draft.type,
      enabled: draft.enabled,
      config: draft.config || {}
    })
    setShow(false)
    setDraft({ type: 'schedule', enabled: true, config: {} })
    load()
  }

  async function remove(id: number) {
    await api.delete(`/triggers/${id}`)
    load()
  }

  async function runWorkflow(workflowId: number) {
    await api.post(`/workflows/${workflowId}/run`, {})
    alert('Workflow started')
  }

  return (
    <div className="d-grid gap-3">
      <div className="d-flex align-items-center gap-2">
        <h2 className="m-0 flex-grow-1">Triggers</h2>
        <Button onClick={() => setShow(true)}>New Trigger</Button>
      </div>
      <Card className="p-3">
        {loading ? 'Loading…' : (
          <Table variant="dark" striped hover responsive className="mb-0 align-middle">
            <thead>
              <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Type</th>
                <th>Workflow</th>
                <th>Enabled</th>
                <th>Last Fired</th>
                <th style={{ width: 220 }}></th>
              </tr>
            </thead>
            <tbody>
              {triggers.map(t => (
                <tr key={t.id}>
                  <td>{t.id}</td>
                  <td>{t.name}</td>
                  <td>{t.type}</td>
                  <td>{t.workflow_id}</td>
                  <td>{t.enabled ? 'Yes' : 'No'}</td>
                  <td>{t.last_fired_at || '—'}</td>
                  <td className="text-end">
                    <div className="d-flex gap-2 justify-content-end">
                      <Button size="sm" variant="outline-light" onClick={() => runWorkflow(t.workflow_id)}>Run</Button>
                      <Button size="sm" variant="outline-danger" onClick={() => remove(t.id)}>Delete</Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Modal show={show} onHide={() => setShow(false)} centered data-bs-theme="dark">
        <Modal.Header closeButton className="bg-dark text-light border-secondary">
          <Modal.Title>Create Trigger</Modal.Title>
        </Modal.Header>
        <Modal.Body className="bg-dark text-light">
          <div className="d-grid gap-3">
            <Form.Group>
              <Form.Label>Name</Form.Label>
              <Form.Control value={draft.name || ''} onChange={e => setDraft(prev => ({ ...prev, name: e.target.value }))} />
            </Form.Group>
            <Form.Group>
              <Form.Label>Workflow ID</Form.Label>
              <Form.Control type="number" value={draft.workflow_id || ''} onChange={e => setDraft(prev => ({ ...prev, workflow_id: Number(e.target.value) }))} />
            </Form.Group>
            <Form.Group>
              <Form.Label>Type</Form.Label>
              <Form.Select value={draft.type} onChange={e => setDraft(prev => ({ ...prev, type: e.target.value as any }))}>
                <option value="schedule">Schedule</option>
                <option value="user">User</option>
                <option value="fs">Filesystem</option>
              </Form.Select>
            </Form.Group>
            {draft.type === 'schedule' && (
              <Form.Group>
                <Form.Label>Cron</Form.Label>
                <Form.Control placeholder="0 * * * *" value={(draft.config as any)?.cron || ''} onChange={e => setDraft(prev => ({ ...prev, config: { ...(prev.config || {}), cron: e.target.value } }))} />
              </Form.Group>
            )}
            {draft.type === 'fs' && (
              <>
                <Form.Group>
                  <Form.Label>Path</Form.Label>
                  <Form.Control value={(draft.config as any)?.path || ''} onChange={e => setDraft(prev => ({ ...prev, config: { ...(prev.config || {}), path: e.target.value } }))} />
                </Form.Group>
                <Form.Group>
                  <Form.Label>Patterns (comma separated)</Form.Label>
                  <Form.Control value={(draft.config as any)?.patterns || ''} onChange={e => setDraft(prev => ({ ...prev, config: { ...(prev.config || {}), patterns: e.target.value } }))} />
                </Form.Group>
              </>
            )}
            <Form.Check type="switch" label="Enabled" checked={!!draft.enabled} onChange={e => setDraft(prev => ({ ...prev, enabled: e.target.checked }))} />
          </div>
        </Modal.Body>
        <Modal.Footer className="bg-dark border-secondary">
          <Button variant="secondary" onClick={() => setShow(false)}>Cancel</Button>
          <Button onClick={save} disabled={!draft.name || !draft.workflow_id}>Save</Button>
        </Modal.Footer>
      </Modal>
    </div>
  )
}


