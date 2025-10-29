import { useEffect, useMemo, useState } from 'react'
import { Button, Card, Table, Modal, Toast, ToastContainer } from 'react-bootstrap'
import { api } from '../../shared/api'
import WorkflowBuilder from './WorkflowBuilder'
import type { BuilderSavePayload } from './WorkflowBuilder'

export type Workflow = { id: number; name: string; path: string; config: Record<string, any> }

const SERVICE_COLORS: Record<string, string> = {
	thumbnail: '#007bff',
	transfer: '#28a745',
	low_res: '#ffc107',
	ftp: '#dc3545',
	converter: '#9c27b0',
	watcher: '#00acc1',
}

type BuilderNode = {
	id: string
	name: string
	service_type: 'thumbnail' | 'transfer' | 'low_res' | 'ftp' | 'converter' | 'watcher'
	on_success_node_id: string | null
	on_failure_node_id: string | null
}

type BuilderWorkflow = {
	name: string
	path: string
	config: Record<string, any>
	nodes: BuilderNode[]
}

type NodeOut = {
	id: number
	workflow_id: number
	name: string
	service_type: BuilderNode['service_type']
	on_success_node_id: number | null
	on_failure_node_id: number | null
}

export default function WorkflowsPage() {
	const [workflows, setWorkflows] = useState<Workflow[]>([])
	const [loading, setLoading] = useState(true)
	const [error, setError] = useState<string | null>(null)
	const [showBuilder, setShowBuilder] = useState(false)
	const [editingId, setEditingId] = useState<number | null>(null)
	const [initialGraph, setInitialGraph] = useState<null | { name: string; rfNodes: any[]; rfEdges: any[] }>(null)
	const [builderKey, setBuilderKey] = useState(0)
	const [deleteTarget, setDeleteTarget] = useState<Workflow | null>(null)
	const [triggerByWorkflow, setTriggerByWorkflow] = useState<Record<number, string>>({})
	const [lastRunByWorkflow, setLastRunByWorkflow] = useState<Record<number, string>>({})
	const [statusByWorkflow, setStatusByWorkflow] = useState<Record<number, 'idle' | 'running'>>({})
	const [lastResultByWorkflow, setLastResultByWorkflow] = useState<Record<number, 'success' | 'failure' | '—'>>({})
	const [nextRunByWorkflow, setNextRunByWorkflow] = useState<Record<number, string>>({})
	const [avgDurationByWorkflow, setAvgDurationByWorkflow] = useState<Record<number, string>>({})
	const [toastShow, setToastShow] = useState(false)
	const [toastMsg, setToastMsg] = useState('')
	const [toastVariant, setToastVariant] = useState<'success' | 'danger'>('success')

	useEffect(() => { load() }, [])

	async function load() {
		setLoading(true); setError(null)
		try {
			const { data } = await api.get<Workflow[]>('/workflows')
			if (Array.isArray(data)) {
				setWorkflows(data)
				void loadWorkflowMeta(data)
			} else {
				console.error('Expected array but got:', data)
				setError('Invalid response format')
				setWorkflows([])
			}
		} catch (e: any) {
			console.error('Load workflows error:', e)
			if (e?.response?.status === 403) {
				setError('Admin privileges required to view workflows.')
			} else if (e?.response?.status === 401) {
				setError('Authentication required.')
			} else {
				setError('Failed to load workflows')
			}
			setWorkflows([])
		} finally { setLoading(false) }
	}

	async function loadWorkflowMeta(list: Workflow[]) {
		try {
			const trigPairs = await Promise.all(list.map(async (w) => {
				try {
					const res = await api.get('/triggers', { params: { workflow_id: w.id } })
					const arr = Array.isArray(res.data) ? res.data : []
					return [w.id, arr[0] ?? null] as const
				} catch {
					return [w.id, null] as const
				}
			}))
			const trigTypeEntries = trigPairs.map(([id, t]) => [id, (t?.type ?? '—') as string])
			setTriggerByWorkflow(Object.fromEntries(trigTypeEntries))
			const nextRunEntries = trigPairs.map(([id, t]) => {
				if (t && t.type === 'schedule' && t.config?.cron) {
					return [id, String(t.config.cron)] as const
				}
				return [id, '—'] as const
			})
			setNextRunByWorkflow(Object.fromEntries(nextRunEntries))

			const lastPairs = await Promise.all(list.map(async (w) => {
				try {
					const res = await api.get(`/logs/workflow/${w.id}`, { params: { limit: 500 } })
					const arr = Array.isArray(res.data) ? res.data : []
					const last = arr[0] ?? null
					// Last run time
					const lastRun = last?.timestamp ?? '—'
					// Status: running if last log within 60s
					let status: 'idle' | 'running' = 'idle'
					try {
						if (last?.timestamp) {
							const ts = new Date(last.timestamp).getTime()
							if (!isNaN(ts) && Date.now() - ts < 60000) status = 'running'
						}
					} catch {}
					// Last result from last log level
					let lastResult: 'success' | 'failure' | '—' = '—'
					if (last?.level) lastResult = String(last.level).toLowerCase() === 'error' ? 'failure' : 'success'
					// Avg duration by execution_id grouping
					const byExec: Record<string, { min?: number; max?: number }> = {}
					for (const log of arr) {
						const exec = log.execution_id
						if (!exec || !log.timestamp) continue
						const t = new Date(log.timestamp).getTime()
						if (isNaN(t)) continue
						if (!byExec[exec]) byExec[exec] = {}
						byExec[exec].min = Math.min(byExec[exec].min ?? t, t)
						byExec[exec].max = Math.max(byExec[exec].max ?? t, t)
					}
					const durations: number[] = []
					Object.values(byExec).forEach(({ min, max }) => {
						if (min != null && max != null && max >= min) durations.push(max - min)
					})
					const avgMs = durations.length ? Math.round(durations.reduce((a, b) => a + b, 0) / durations.length) : 0
					const avgStr = avgMs ? `${Math.round(avgMs / 1000)}s` : '—'
					return [w.id, { lastRun, status, lastResult, avgStr }] as const
				} catch {
					return [w.id, { lastRun: '—', status: 'idle' as const, lastResult: '—' as const, avgStr: '—' }] as const
				}
			}))
			const lastRunEntries = lastPairs.map(([id, meta]) => [id, meta.lastRun])
			setLastRunByWorkflow(Object.fromEntries(lastRunEntries))
			const statusEntries = lastPairs.map(([id, meta]) => [id, meta.status])
			setStatusByWorkflow(Object.fromEntries(statusEntries))
			const resultEntries = lastPairs.map(([id, meta]) => [id, meta.lastResult])
			setLastResultByWorkflow(Object.fromEntries(resultEntries))
			const avgEntries = lastPairs.map(([id, meta]) => [id, meta.avgStr])
			setAvgDurationByWorkflow(Object.fromEntries(avgEntries))
		} catch (e) {
			console.warn('Failed loading workflow meta (non-fatal):', e)
		}
	}

	function makeInitialGraph(name: string, nodes: NodeOut[]) {
		const uniqueMap = new Map<number, NodeOut>()
		nodes.forEach(n => { if (!uniqueMap.has(n.id)) uniqueMap.set(n.id, n) })
		const unique = Array.from(uniqueMap.values())

		const rfNodes = unique.map((n, idx) => ({
			id: String(n.id),
			type: 'service',
			position: { x: 100 + (idx % 4) * 220, y: 100 + Math.floor(idx / 4) * 140 },
			data: { 
				label: n.name, 
				name: n.name, // Custom name from database
				type: n.service_type, 
				color: SERVICE_COLORS[n.service_type] ?? '#2b2f42' 
			},
		}))
		const edgeSet = new Set<string>()
		const edges: any[] = []
		unique.forEach(n => {
			if (n.on_success_node_id) {
				const key = `s-${n.id}-${n.on_success_node_id}`
				if (!edgeSet.has(key)) { edgeSet.add(key); edges.push({ id: key, source: String(n.id), target: String(n.on_success_node_id), type: 'success' }) }
			}
			if (n.on_failure_node_id) {
				const key = `f-${n.id}-${n.on_failure_node_id}`
				if (!edgeSet.has(key)) { edgeSet.add(key); edges.push({ id: key, source: String(n.id), target: String(n.on_failure_node_id), type: 'failure' }) }
			}
		})
		return { name, rfNodes, rfEdges: edges }
	}

	async function openCreate() {
		setEditingId(null)
		setInitialGraph(null)
		setBuilderKey(k => k + 1)
		setShowBuilder(true)
	}

	async function openEdit(w: Workflow) {
		setEditingId(w.id)
		setInitialGraph(null)
		setBuilderKey(k => k + 1)
		setShowBuilder(true)
		try {
			const { data } = await api.get<NodeOut[]>(`/workflows/${w.id}/nodes`)
			const graph = makeInitialGraph(w.name, data)
			try {
				const trigRes = await api.get(`/triggers`, { params: { workflow_id: w.id } })
				const arr = Array.isArray(trigRes.data) ? trigRes.data : []
				if (arr.length > 0) {
					;(graph as any).trigger = { type: arr[0].type, config: arr[0].config }
				}
			} catch {}
			setInitialGraph(graph)
		} catch (e) {
			console.error('Failed to load workflow nodes for edit:', e)
			alert('Failed to open workflow for edit')
			setShowBuilder(false)
		}
	}

	async function handleSaveWorkflow(workflow: BuilderWorkflow | BuilderSavePayload) {
		let createdWorkflowId: number | null = null
		if (editingId == null) {
			// CREATE MODE (unchanged)
			try {
				const createRes = await api.post<Workflow>('/workflows', { name: workflow.name, path: workflow.path, config: workflow.config })
				createdWorkflowId = createRes.data.id
			} catch (e) { console.error('Create workflow failed:', e); alert('Failed to save workflow'); return }

			const idMap = new Map<string, number>()
			for (const n of workflow.nodes) {
				try { const res = await api.post(`/workflows/${createdWorkflowId}/nodes`, { workflow_id: createdWorkflowId, name: n.name, service_type: n.service_type, on_success_node_id: null, on_failure_node_id: null }); idMap.set(n.id, res.data.id) } catch (e) { console.warn('Node create failed (continuing):', n, e) }
			}
			for (const n of workflow.nodes) {
				try { const createdId = idMap.get(n.id); if (!createdId) continue; const mappedSuccess = n.on_success_node_id ? idMap.get(n.on_success_node_id) ?? null : null; const mappedFailure = n.on_failure_node_id ? idMap.get(n.on_failure_node_id) ?? null : null; if (mappedSuccess !== null || mappedFailure !== null) { await api.put(`/workflows/nodes/${createdId}`, { name: n.name, service_type: n.service_type, on_success_node_id: mappedSuccess, on_failure_node_id: mappedFailure }) } } catch (e) { console.warn('Node wiring failed (continuing):', n, e) }
			}
		} else {
			// EDIT MODE: update workflow, then replace nodes with bulk cleanup
			try { await api.put(`/workflows/${editingId}`, { name: workflow.name, path: workflow.path, config: workflow.config }) } catch (e) { console.error('Update workflow failed:', e); alert('Failed to save workflow'); return }

			// Bulk delete all nodes
			try { await api.delete(`/workflows/${editingId}/nodes`) } catch (e) { console.warn('Bulk delete nodes failed (continuing):', e) }

			const idMap = new Map<string, number>()
			for (const n of workflow.nodes) {
				try { const res = await api.post(`/workflows/${editingId}/nodes`, { workflow_id: editingId, name: n.name, service_type: n.service_type, on_success_node_id: null, on_failure_node_id: null }); idMap.set(n.id, res.data.id) } catch (e) { console.warn('Node create failed (continuing):', n, e) }
			}
			for (const n of workflow.nodes) {
				try { const createdId = idMap.get(n.id); if (!createdId) continue; const mappedSuccess = n.on_success_node_id ? idMap.get(n.on_success_node_id) ?? null : null; const mappedFailure = n.on_failure_node_id ? idMap.get(n.on_failure_node_id) ?? null : null; if (mappedSuccess !== null || mappedFailure !== null) { await api.put(`/workflows/nodes/${createdId}`, { name: n.name, service_type: n.service_type, on_success_node_id: mappedSuccess, on_failure_node_id: mappedFailure }) } } catch (e) { console.warn('Node wiring failed (continuing):', n, e) }
			}
		}

		// Create trigger if builder stored a pending preference
		try {
			const pending = localStorage.getItem('pending_trigger')
			if (pending) {
				localStorage.removeItem('pending_trigger')
				const pref = JSON.parse(pending)
				const wfId = editingId == null ? createdWorkflowId : editingId
				if (wfId && pref?.type) {
					const body: any = { name: `wf${wfId}-${pref.type}`, workflow_id: wfId, type: pref.type, enabled: true, config: {} }
					if (pref.type === 'schedule' && pref.cron) body.config.cron = pref.cron
					await api.post('/triggers', body)
				}
			}
		} catch (e) { console.warn('Creating trigger failed (non-fatal):', e) }

		try { await load() } catch (e) { console.warn('Refresh failed after save (non-fatal):', e) }
		setShowBuilder(false)
	}

	async function actuallyDelete(id: number) {
		try {
			const token = localStorage.getItem('token')
			console.log('Issuing DELETE (fetch) to', `/workflows/${id}`)
			const res = await fetch(`/workflows/${id}`, { method: 'DELETE', headers: token ? { Authorization: `Bearer ${token}` } : undefined })
			console.log('Fetch delete status', res.status)
			if (!res.ok && res.status !== 204) throw new Error(`Delete failed with status ${res.status}`)
			setWorkflows(prev => prev.filter(item => item.id !== id))
			setDeleteTarget(null)
			load().catch(e => console.warn('Refresh after delete failed (non-fatal):', e))
		} catch (e: any) { console.error('Delete workflow failed:', e); alert(`Failed to delete workflow${e?.message ? ` (${e.message})` : ''}`) }
	}

	async function runWorkflow(id: number) {
		try {
			await api.post(`/workflows/${id}/run`)
			// Refresh last run metadata
			await loadWorkflowMeta([{ id, name: '', path: '', config: {} } as Workflow])
			setToastVariant('success')
			setToastMsg(`Workflow #${id} started`)
			setToastShow(true)
		} catch (e) {
			console.error('Run workflow failed:', e)
			setToastVariant('danger')
			setToastMsg(`Failed to start workflow #${id}`)
			setToastShow(true)
		}
	}

	// If showing builder, render it as full page
	if (showBuilder) {
		return (
			<>
			<WorkflowBuilder
				key={builderKey}
				show={showBuilder}
				onHide={() => setShowBuilder(false)}
				initial={initialGraph}
				onSave={handleSaveWorkflow as (w: BuilderSavePayload) => void}
			/>
			<ToastContainer position="bottom-end" className="p-3">
				<Toast bg={toastVariant} onClose={() => setToastShow(false)} show={toastShow} delay={2500} autohide>
					<Toast.Body className="text-white">{toastMsg}</Toast.Body>
				</Toast>
			</ToastContainer>
			</>
		)
	}

	return (
		<>
		<div className="d-grid gap-3">
			<div className="d-flex align-items-center gap-2">
				<h2 className="m-0 flex-grow-1">Workflows</h2>
				<Button onClick={openCreate}>Create Workflow</Button>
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
								<th>Name</th>
								<th>Status</th>
								<th>Last result</th>
								<th>Trigger</th>
								<th>Next run</th>
								<th>Avg duration</th>
								<th style={{ width: 180 }}></th>
							</tr>
						</thead>
						<tbody>
							{workflows.map(w => (
								<tr key={w.id}>
									<td>{w.id}</td>
									<td>{w.name}</td>
									<td><span className={`badge ${statusByWorkflow[w.id] === 'running' ? 'bg-info' : 'bg-secondary'}`}>{statusByWorkflow[w.id] ?? 'idle'}</span></td>
									<td><span className={`badge ${lastResultByWorkflow[w.id] === 'failure' ? 'bg-danger' : lastResultByWorkflow[w.id] === 'success' ? 'bg-success' : 'bg-secondary'}`}>{lastResultByWorkflow[w.id] ?? '—'}</span></td>
									<td>{triggerByWorkflow[w.id] ?? '—'}</td>
									<td><code>{nextRunByWorkflow[w.id] ?? '—'}</code></td>
									<td><code>{avgDurationByWorkflow[w.id] ?? '—'}</code></td>
									<td className="text-end">
										<div className="d-flex gap-2 justify-content-end">
											{(triggerByWorkflow[w.id] ?? '—') === 'user' && (
												<Button size="sm" variant="outline-success" onClick={() => runWorkflow(w.id)}>Run</Button>
											)}
											<Button size="sm" variant="outline-light" onClick={() => openEdit(w)}>Edit</Button>
											<Button size="sm" variant="outline-danger" type="button" onClick={(e) => { e.preventDefault(); e.stopPropagation(); setDeleteTarget(w) }}>Delete</Button>
										</div>
									</td>
								</tr>
							))}
						</tbody>
					</Table>
				)}
			</Card>

			{/* Confirm Delete Modal */}
			<Modal show={!!deleteTarget} onHide={() => setDeleteTarget(null)} centered data-bs-theme="dark">
				<Modal.Header closeButton className="bg-dark text-light border-secondary">
					<Modal.Title>Delete Workflow</Modal.Title>
				</Modal.Header>
				<Modal.Body className="bg-dark text-light">
					Are you sure you want to delete <strong>{deleteTarget?.name}</strong>?
				</Modal.Body>
				<Modal.Footer className="bg-dark border-secondary">
					<Button variant="secondary" onClick={() => setDeleteTarget(null)}>Cancel</Button>
					<Button variant="danger" onClick={() => { if (deleteTarget) actuallyDelete(deleteTarget.id) }}>Delete</Button>
				</Modal.Footer>
			</Modal>
		</div>
		<ToastContainer position="bottom-end" className="p-3">
			<Toast bg={toastVariant} onClose={() => setToastShow(false)} show={toastShow} delay={2500} autohide>
				<Toast.Body className="text-white">{toastMsg}</Toast.Body>
			</Toast>
		</ToastContainer>
		</>
	)
}
