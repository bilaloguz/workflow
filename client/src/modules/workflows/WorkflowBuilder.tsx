import React, { useState, useCallback, useEffect, useRef } from 'react'
import ReactFlow, {
  Node,
  Edge,
  addEdge,
  Connection,
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  NodeTypes,
  EdgeTypes,
  Handle,
  Position,
} from 'reactflow'
import 'reactflow/dist/style.css'
import { Button, Modal, Form, Row, Col, InputGroup } from 'react-bootstrap'

// shallow compare helper
function idsEqual(a: string[], b: string[]) {
  if (a === b) return true
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false
  return true
}

export type BuilderSaveNode = {
  id: string
  name: string
  service_type: 'thumbnail' | 'transfer' | 'low_res' | 'ftp' | 'converter' | 'watcher' | 'database' | 'mediainfo'
  on_success_node_id: string | null
  on_failure_node_id: string | null
  settings?: any
}

export type BuilderSavePayload = {
  name: string
  path: string
  config: Record<string, any>
  nodes: BuilderSaveNode[]
}

type InitialGraph = {
  name: string
  rfNodes: Node[]
  rfEdges: Edge[]
  nodeSettings?: Record<string, any>
  trigger?: { type: 'schedule' | 'user' | 'fs'; config?: any }
}

// Custom node types
const ServiceNode = ({ data, selected }: { data: any; selected: boolean }) => {
  const [isEditing, setIsEditing] = useState(false)
  const [editName, setEditName] = useState(data.name || data.label)
  
  const handleNameSubmit = () => {
    if (editName.trim() && editName !== data.name) {
      data.onNameChange?.(editName.trim())
    }
    setIsEditing(false)
  }
  
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleNameSubmit()
    } else if (e.key === 'Escape') {
      setEditName(data.name || data.label)
      setIsEditing(false)
    }
  }
  
  return (
    <div
      style={{
        background: data.color,
        border: `2px solid ${selected ? '#6a5acd' : '#333'}`,
        borderRadius: '4px',
        width: 130,
        height: 130,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        textAlign: 'center',
        color: 'white',
        fontWeight: 'bold',
        boxShadow: selected ? '0 0 0 3px rgba(106,90,205,0.35)' : 'none',
        transition: 'box-shadow .12s ease, border-color .12s ease',
        cursor: 'pointer',
        position: 'relative',
        padding: 8,
      }}
    >
      <button
        onClick={(e) => { e.stopPropagation(); data.onOpenSettings?.(data.nodeId) }}
        style={{ position: 'absolute', top: 4, right: 4, background: 'transparent', border: 'none', color: '#fff', opacity: 0.9, cursor: 'pointer' }}
        title="Settings"
      >
        ⚙️
      </button>
      <Handle type="target" position={Position.Left} style={{ background: '#ccc', width: 10, height: 10, top: '50%', transform: 'translateY(-50%)' }} />
      
      {isEditing ? (
        <input
          type="text"
          value={editName}
          onChange={(e) => setEditName(e.target.value)}
          onBlur={handleNameSubmit}
          onKeyDown={handleKeyDown}
          style={{
            background: 'transparent',
            border: 'none',
            color: 'white',
            textAlign: 'center',
            fontWeight: 'bold',
            fontSize: '12px',
            width: '100%',
            outline: 'none'
          }}
          autoFocus
        />
      ) : (
        <div 
          onDoubleClick={() => setIsEditing(true)}
          style={{ fontSize: '12px', lineHeight: '1.2', cursor: 'text' }}
          title="Double-click to edit name"
        >
          {data.name || data.label}
        </div>
      )}
      
      <div style={{ fontSize: '10px', opacity: 0.8, marginTop: '4px' }}>
        {data.label}
      </div>
      
      <Handle type="source" position={Position.Right} style={{ background: '#ccc', width: 10, height: 10, top: '50%', transform: 'translateY(-50%)' }} />
    </div>
  )
}

const nodeTypes: NodeTypes = {
  service: ServiceNode,
}

// Custom edge types for success/failure
const SuccessEdge = ({ id, sourceX, sourceY, targetX, targetY }: any) => {
  const midX = (sourceX + targetX) / 2
  const midY = (sourceY + targetY) / 2
  const offset = Math.min(50, Math.abs(targetX - sourceX) * 0.3)
  
  // Create a curved path with control points
  const path = `M ${sourceX} ${sourceY} Q ${midX} ${sourceY + offset} ${targetX} ${targetY}`
  
  return (
    <path 
      d={path} 
      stroke="#28a745" 
      strokeWidth="3" 
      fill="none" 
      markerEnd="url(#success-arrow)"
      style={{ filter: 'drop-shadow(0 2px 4px rgba(40, 167, 69, 0.3))' }}
    />
  )
}

const FailureEdge = ({ id, sourceX, sourceY, targetX, targetY }: any) => {
  const midX = (sourceX + targetX) / 2
  const midY = (sourceY + targetY) / 2
  const offset = Math.min(50, Math.abs(targetX - sourceX) * 0.3)
  
  // Create a curved path with control points
  const path = `M ${sourceX} ${sourceY} Q ${midX} ${sourceY + offset} ${targetX} ${targetY}`
  
  return (
    <path 
      d={path} 
      stroke="#dc3545" 
      strokeWidth="3" 
      fill="none" 
      markerEnd="url(#failure-arrow)"
      style={{ filter: 'drop-shadow(0 2px 4px rgba(220, 53, 69, 0.3))' }}
    />
  )
}

const edgeTypes: EdgeTypes = { success: SuccessEdge, failure: FailureEdge }

// Service definitions
const services = [
  { type: 'thumbnail', label: 'Thumbnail', color: '#007bff' },
  { type: 'transfer', label: 'Transfer', color: '#28a745' },
  { type: 'low_res', label: 'Low Res', color: '#ffc107' },
  { type: 'ftp', label: 'FTP', color: '#dc3545' },
  { type: 'converter', label: 'Converter', color: '#9c27b0' },
  { type: 'watcher', label: 'Watcher', color: '#00acc1' },
  { type: 'database', label: 'Database', color: '#54a0ff' },
  { type: 'mediainfo', label: 'MediaInfo', color: '#9c88ff' },
]

interface WorkflowBuilderProps {
  show: boolean
  onHide: () => void
  onSave: (workflow: BuilderSavePayload) => void
  initial?: InitialGraph | null
}

export default function WorkflowBuilder({ show, onHide, onSave, initial }: WorkflowBuilderProps) {
  console.log('[DEBUG] WorkflowBuilder render - props:', { show, initial: !!initial, initialData: initial })
  
  const [nodes, setNodes, onNodesChange] = useNodesState([])
  
  // Debug ReactFlow's onNodesChange
  const debugOnNodesChange = useCallback((changes: any) => {
    console.log('[DEBUG] ReactFlow onNodesChange called with:', changes.length, 'changes:', changes)
    if (changes.some((c: any) => c.type === 'remove' && c.item)) {
      console.log('[DEBUG] WARNING: ReactFlow is removing nodes!')
    }
    onNodesChange(changes)
  }, [onNodesChange])
  
  // Debug nodes state changes
  useEffect(() => {
    console.log('[DEBUG] nodes state changed:', nodes.length, 'nodes:', nodes.map(n => ({ id: n.id, type: n.data?.type })))
  }, [nodes])

  // Debug when setNodes is called
  const debugSetNodes = useCallback((newNodes: any) => {
    console.log('[DEBUG] setNodes called with:', newNodes.length, 'nodes')
    if (newNodes.length === 0) {
      console.log('[DEBUG] WARNING: setNodes called with empty array!')
      console.trace('[DEBUG] Stack trace for setNodes([])')
    }
    setNodes(newNodes)
  }, [setNodes])
  const [edges, setEdges, onEdgesChange] = useEdgesState([])
  const [workflowName, setWorkflowName] = useState('')
  const [triggerType, setTriggerType] = useState<'schedule' | 'user' | 'fs'>('user')
  const [fsForced, setFsForced] = useState(false)
  const [cronText, setCronText] = useState('')
  const [selectedNodeIds, setSelectedNodeIds] = useState<string[]>([])
  const [selectedEdgeIds, setSelectedEdgeIds] = useState<string[]>([])
  const failureModeRef = useRef(false)
  const lastDropPosRef = useRef<{ x: number; y: number } | null>(null)
  const [nodeSettingsText, setNodeSettingsText] = useState<Record<string, string>>({})
  const [settingsModalId, setSettingsModalId] = useState<string | null>(null)
  const [settingsDraft, setSettingsDraft] = useState<any>({})
  const [settingsType, setSettingsType] = useState<string>('')
  const flowWrapperRef = useRef<HTMLDivElement | null>(null)
  const projectRef = useRef<null | ((pos: { x: number; y: number }) => { x: number; y: number })>(null)
  const [fsModalOpen, setFsModalOpen] = useState(false)
  const [fsPath, setFsPath] = useState<string>('/')
  const [fsItems, setFsItems] = useState<{ name: string; path: string }[]>([])
  const [fsParent, setFsParent] = useState<string | null>(null)
  const [fsTargetNodeId, setFsTargetNodeId] = useState<string | null>(null)
  const [fsTargetField, setFsTargetField] = useState<string | null>(null)
  const [ffmpegFormats, setFfmpegFormats] = useState<{ code: string; description: string }[]>([])
  const [ffmpegFormatsLoaded, setFfmpegFormatsLoaded] = useState(false)
  const [ffmpegAudioCodecs, setFfmpegAudioCodecs] = useState<{ code: string; description: string }[]>([])
  const [ffmpegAudioCodecsLoaded, setFfmpegAudioCodecsLoaded] = useState(false)
  const [ffmpegVideoCodecs, setFfmpegVideoCodecs] = useState<{ code: string; description: string }[]>([])
  const [ffmpegVideoCodecsLoaded, setFfmpegVideoCodecsLoaded] = useState(false)
  const [modalPosition, setModalPosition] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const [dragOffset, setDragOffset] = useState({ x: 0, y: 0 })
  const [hasInitialized, setHasInitialized] = useState(false)
  
  // Use ref to always get current nodes state
  const nodesRef = useRef(nodes)
  nodesRef.current = nodes
  
  // Handle node name changes
  const handleNodeNameChange = useCallback((nodeId: string, newName: string) => {
    debugSetNodes((nds: any) => 
      nds.map((n: any) => 
        n.id === nodeId 
          ? { ...n, data: { ...n.data, name: newName } }
          : n
      )
    )
  }, [debugSetNodes])
  
  // no persistent hidden input; we'll create one programmatically when needed

  function openSettings(id: string) {
    setSettingsModalId(id)
    const currentNodes = nodesRef.current
    console.log('[DEBUG] openSettings - nodes array:', currentNodes.map(n => ({ id: n.id, type: n.data?.type })))
    const n = currentNodes.find(n => String(n.id) === String(id)) as any
    const type = n?.data?.type || ''
    console.log('[DEBUG] openSettings:', { id, node: n, type, data: n?.data, nodesCount: currentNodes.length })
    setSettingsType(type)
    try {
      const raw = nodeSettingsText[id]
      const parsed = raw ? JSON.parse(raw) : {}
      // Include current node name in settings draft
      setSettingsDraft({ ...parsed, name: n?.data?.name || '' })
    } catch {
      setSettingsDraft({ name: n?.data?.name || '' })
    }
    // Reset modal position when opening
    setModalPosition({ x: 0, y: 0 })
  }

  const handleMouseDown = (e: React.MouseEvent) => {
    // Only allow dragging from the header, not the entire modal
    if (e.target === e.currentTarget || (e.target as HTMLElement).closest('.modal-title')) {
      e.preventDefault()
      setIsDragging(true)
      
      // Use the current modal position to calculate accurate offset
      setDragOffset({
        x: e.clientX - modalPosition.x,
        y: e.clientY - modalPosition.y
      })
    }
  }

  const handleMouseMove = (e: React.MouseEvent) => {
    // This is handled by the global mouse move listener
  }

  const handleMouseUp = () => {
    // This is handled by the global mouse up listener
  }

  function applyDefaultsForWatcher(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Watcher Service'
    if (out.watchPath == null) out.watchPath = ''
    if (out.pattern == null) out.pattern = '*'
    if (out.recursive == null) out.recursive = true
    if (out.ensureComplete == null) out.ensureComplete = true
    if (out.sizeCheckIntervalMs == null) out.sizeCheckIntervalMs = 1000
    if (out.sizeStableChecks == null) out.sizeStableChecks = 3
    if (out.ignoreExtensions == null) out.ignoreExtensions = []
    // minFileSizeBytes optional
    return out
  }

  function applyDefaultsForConverter(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Converter Service'
    if (out.inputPath == null) out.inputPath = ''
    if (out.outputPath == null) out.outputPath = ''
    if (out.format == null) out.format = 'mp4'
    if (out.crf == null) out.crf = 25
    if (out.audioCodec == null) out.audioCodec = 'aac'
    if (out.videoCodec == null) out.videoCodec = 'h264'
    return out
  }

  function applyDefaultsForLowRes(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Low Res Service'
    if (out.inputPath == null) out.inputPath = ''
    if (out.outputPath == null) out.outputPath = ''
    if (out.format == null) out.format = 'mp4'
    if (out.crf == null) out.crf = 28
    if (out.audioCodec == null) out.audioCodec = 'aac'
    if (out.videoCodec == null) out.videoCodec = 'h264'
    if (out.resolution == null) out.resolution = '720p'
    if (out.fps == null) out.fps = 30
    return out
  }

  function applyDefaultsForTransfer(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Transfer Service'
    if (out.srcPath == null) out.srcPath = ''
    if (out.destPath == null) out.destPath = ''
    if (out.overwrite == null) out.overwrite = false
    if (out.verifyChecksum == null) out.verifyChecksum = true
    if (out.transferMode == null) out.transferMode = 'copy'
    if (out.bufferSizeMB == null) out.bufferSizeMB = 64
    if (out.preservePermissions == null) out.preservePermissions = true
    if (out.multiThreaded == null) out.multiThreaded = false
    if (out.threadCount == null) out.threadCount = 4
    if (out.chunkSizeMB == null) out.chunkSizeMB = 16
    return out
  }

  function applyDefaultsForThumbnail(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Thumbnail Service'
    if (out.width == null) out.width = 320
    if (out.height == null) out.height = 240
    if (out.format == null) out.format = 'webp'
    if (out.quality == null) out.quality = 85
    if (out.preserveAspectRatio == null) out.preserveAspectRatio = true
    if (out.framePosition == null) out.framePosition = 0
    if (out.smartCrop == null) out.smartCrop = false
    return out
  }

  function applyDefaultsForDatabase(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'Database Service'
    if (out.dbType == null) out.dbType = 'sqlite'
    if (out.operationType == null) out.operationType = 'insert'
    if (out.connectionString == null) out.connectionString = ''
    if (out.tableName == null) out.tableName = ''
    if (out.schema == null) out.schema = 'public'
    if (out.sqlQuery == null) out.sqlQuery = ''
    if (out.batchSize == null) out.batchSize = 1000
    if (out.timeout == null) out.timeout = 30
    if (out.useConnectionPooling == null) out.useConnectionPooling = false
    if (out.autoCommit == null) out.autoCommit = true
    if (out.maxConnections == null) out.maxConnections = 10
    if (out.logQueries == null) out.logQueries = false
    return out
  }

  function applyDefaultsForFtp(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'FTP Service'
    if (out.host == null) out.host = ''
    if (out.port == null) out.port = 21
    if (out.username == null) out.username = ''
    if (out.password == null) out.password = ''
    if (out.remotePath == null) out.remotePath = ''
    if (out.passive == null) out.passive = true
    if (out.tls == null) out.tls = false
    return out
  }

  function applyDefaultsForMediaInfo(s: any) {
    const out: any = { ...s }
    if (out.name == null) out.name = 'MediaInfo Service'
    if (out.inputPath == null) out.inputPath = ''
    if (out.outputFormat == null) out.outputFormat = 'json'
    if (out.metadataFields == null) out.metadataFields = ['format', 'duration', 'fileSize', 'videoCodec', 'width', 'height', 'frameRate', 'audioCodec', 'audioChannels', 'audioSampleRate']
    if (out.outputPath == null) out.outputPath = ''
    return out
  }

  useEffect(() => {
    console.log('[DEBUG] useEffect triggered:', { show, initial: !!initial, initialData: initial })
    if (!show) return
    
    // Load initial workflow data if provided
    if (initial) {
      console.log('[DEBUG] Loading initial workflow:', initial)
      debugSetNodes(initial.rfNodes || [])
      setEdges(initial.rfEdges || [])
      setWorkflowName(initial.name || '')
      if ((initial as any).trigger) {
        try {
          const t = (initial as any).trigger
          if (t?.type) setTriggerType(t.type)
          if (t?.config?.cron) setCronText(t.config.cron)
        } catch {}
      }
      if (initial.nodeSettings) {
        setNodeSettingsText(initial.nodeSettings)
        // Update node names from settings if available
        const updatedNodes = (initial.rfNodes || []).map((node: any) => {
          const settings = initial.nodeSettings?.[node.id]
          if (settings) {
            try {
              const parsed = JSON.parse(settings)
              if (parsed.name && parsed.name.trim()) {
                return {
                  ...node,
                  data: { ...node.data, name: parsed.name.trim() }
                }
              }
            } catch (e) {
              console.warn('Failed to parse node settings:', e)
            }
          }
          return node
        })
        debugSetNodes(updatedNodes)
      }
    } else if (!hasInitialized) {
      // Clear everything for new workflow (only once)
      console.log('[DEBUG] No initial data, clearing workflow - THIS IS CLEARING YOUR NODES!')
      debugSetNodes([])
      setEdges([])
      setWorkflowName('')
      setNodeSettingsText({})
      setHasInitialized(true)
    }
    
    lastDropPosRef.current = null
    // Load ffmpeg formats from cache or fetch once
    const cached = localStorage.getItem('ffmpeg_formats')
    console.log('[FFMPEG] Loading formats, cached:', cached ? 'yes' : 'no')
    if (cached) {
      try {
        setFfmpegFormats(JSON.parse(cached))
        setFfmpegFormatsLoaded(true)
        console.log('[FFMPEG] Loaded formats from cache')
      } catch (e) {
        localStorage.removeItem('ffmpeg_formats')
      }
    }
    
    if (!ffmpegFormatsLoaded) {
      console.log('[FFMPEG] Fetching formats from backend...')
      fetch('/fs/ffmpeg/formats', { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
        .then(r => r.json())
        .then(d => {
          console.log('[FFMPEG] Formats response:', d)
          const formats = d.formats || []
          setFfmpegFormats(formats)
          setFfmpegFormatsLoaded(true)
          localStorage.setItem('ffmpeg_formats', JSON.stringify(formats))
          console.log('[FFMPEG] Set formats, count:', formats.length)
        })
        .catch(err => {
          console.warn('Failed to load ffmpeg formats:', err)
          const fallback = [
            { code: 'mp4', description: 'MP4 (MPEG-4 Part 14)' },
            { code: 'mov', description: 'QuickTime / MOV' },
            { code: 'mkv', description: 'Matroska' },
            { code: 'avi', description: 'AVI (Audio Video Interleaved)' },
            { code: 'mp3', description: 'MP3 (MPEG audio layer 3)' },
            { code: 'wav', description: 'WAV / WAVE (Waveform Audio)' },
            { code: 'flac', description: 'FLAC (Free Lossless Audio Codec)' },
            { code: 'webm', description: 'WebM' }
          ]
          setFfmpegFormats(fallback)
          setFfmpegFormatsLoaded(true)
          localStorage.setItem('ffmpeg_formats', JSON.stringify(fallback))
          console.log('[FFMPEG] Set fallback formats, count:', fallback.length)
        })
    }

    // Load audio codecs
    const cachedAudio = localStorage.getItem('ffmpeg_audio_codecs')
    console.log('[FFMPEG] Loading audio codecs, cached:', cachedAudio ? 'yes' : 'no')
    if (cachedAudio) {
      try {
        setFfmpegAudioCodecs(JSON.parse(cachedAudio))
        setFfmpegAudioCodecsLoaded(true)
        console.log('[FFMPEG] Loaded audio codecs from cache')
      } catch (e) {
        localStorage.removeItem('ffmpeg_audio_codecs')
      }
    }
    
    if (!ffmpegAudioCodecsLoaded) {
      console.log('[FFMPEG] Fetching audio codecs from backend...')
      fetch('/fs/ffmpeg/audio-codecs', { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
        .then(r => r.json())
        .then(d => {
          console.log('[FFMPEG] Audio codecs response:', d)
          const codecs = d.codecs || []
          setFfmpegAudioCodecs(codecs)
          setFfmpegAudioCodecsLoaded(true)
          localStorage.setItem('ffmpeg_audio_codecs', JSON.stringify(codecs))
          console.log('[FFMPEG] Set audio codecs, count:', codecs.length)
        })
        .catch(err => {
          console.warn('Failed to load ffmpeg audio codecs:', err)
          const fallback = [
            { code: 'aac', description: 'AAC (Advanced Audio Coding)' },
            { code: 'opus', description: 'Opus' },
            { code: 'mp3', description: 'MP3 (MPEG audio layer 3)' },
            { code: 'pcm_s16le', description: 'PCM signed 16-bit little-endian' },
            { code: 'flac', description: 'FLAC (Free Lossless Audio Codec)' }
          ]
          setFfmpegAudioCodecs(fallback)
          setFfmpegAudioCodecsLoaded(true)
          localStorage.setItem('ffmpeg_audio_codecs', JSON.stringify(fallback))
          console.log('[FFMPEG] Set fallback audio codecs, count:', fallback.length)
        })
    }

    // Load video codecs
    const cachedVideo = localStorage.getItem('ffmpeg_video_codecs')
    console.log('[FFMPEG] Loading video codecs, cached:', cachedVideo ? 'yes' : 'no')
    if (cachedVideo) {
      try {
        setFfmpegVideoCodecs(JSON.parse(cachedVideo))
        setFfmpegVideoCodecsLoaded(true)
        console.log('[FFMPEG] Loaded video codecs from cache')
      } catch (e) {
        localStorage.removeItem('ffmpeg_video_codecs')
      }
    }
    
    if (!ffmpegVideoCodecsLoaded) {
      console.log('[FFMPEG] Fetching video codecs from backend...')
      fetch('/fs/ffmpeg/video-codecs', { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
        .then(r => r.json())
        .then(d => {
          console.log('[FFMPEG] Video codecs response:', d)
          const codecs = d.codecs || []
          setFfmpegVideoCodecs(codecs)
          setFfmpegVideoCodecsLoaded(true)
          localStorage.setItem('ffmpeg_video_codecs', JSON.stringify(codecs))
          console.log('[FFMPEG] Set video codecs, count:', codecs.length)
        })
        .catch(err => {
          console.warn('Failed to load ffmpeg video codecs:', err)
          const fallback = [
            { code: 'h264', description: 'H.264 / AVC / MPEG-4 AVC' },
            { code: 'h265', description: 'H.265 / HEVC' },
            { code: 'vp9', description: 'VP9' },
            { code: 'av1', description: 'AV1' },
            { code: 'mpeg4', description: 'MPEG-4 part 2' }
          ]
          setFfmpegVideoCodecs(fallback)
          setFfmpegVideoCodecsLoaded(true)
          localStorage.setItem('ffmpeg_video_codecs', JSON.stringify(fallback))
          console.log('[FFMPEG] Set fallback video codecs, count:', fallback.length)
        })
    }
    if (initial) {
            const enhanced = initial.rfNodes.map(n => ({
        ...n,
        data: { 
          ...n.data, 
          nodeId: String(n.id), 
          onOpenSettings: openSettings,
          onNameChange: (newName: string) => handleNodeNameChange(String(n.id), newName)
        },
      }))
      debugSetNodes(enhanced)
      setEdges(initial.rfEdges)
      setWorkflowName(initial.name)
      const settings: Record<string, string> = {}
      enhanced.forEach(n => { const s = initial.nodeSettings?.[String(n.id)] ?? {}; settings[String(n.id)] = JSON.stringify(s, null, 2) })
      setNodeSettingsText(settings)
      if (enhanced.length > 0) { const last = enhanced[enhanced.length - 1]; lastDropPosRef.current = { x: (last as any).position.x, y: (last as any).position.y } }
    } else {
      setWorkflowName('')
    }
  }, [show, initial, setNodes, setEdges])

  const onConnect = useCallback(
    (params: Connection) => {
      setEdges((eds) => addEdge({ ...params, type: failureModeRef.current ? 'failure' : 'success' }, eds))

      // Limited auto-fill: if single start node is watcher and this is a success edge from watcher -> service,
      // prefill target node's input-like path from watcher's watchPath when empty.
      try {
        const nodeMap = new Map(nodes.map((n: any) => [String(n.id), n]))
        const src = nodeMap.get(String((params as any).source))
        const tgt = nodeMap.get(String((params as any).target))
        if (!src || !tgt) return
        const isSuccess = !failureModeRef.current
        const isWatcher = src?.data?.type === 'watcher'
        if (!isSuccess || !isWatcher) return

        // Determine if single start is watcher
        const nodeIds = new Set(nodes.map((n: any) => n.id))
        const targetsWithIncoming = new Set(edges.map((e: any) => e.target))
        const startNodes = nodes.filter((n: any) => nodeIds.has(n.id) && !targetsWithIncoming.has(n.id))
        const singleStart = startNodes.length === 1 ? startNodes[0] : null
        if (!singleStart || singleStart.id !== src.id) return

        // Read watcher settings
        const watcherSettingsRaw = nodeSettingsText[String(src.id)]
        let watchPath: string | undefined
        if (watcherSettingsRaw) {
          try { watchPath = JSON.parse(watcherSettingsRaw)?.watchPath } catch {}
        }
        if (!watchPath || !String(watchPath).trim()) return

        // Target mapping by service type
        const targetType = tgt?.data?.type
        const targetId = String(tgt.id)
        const raw = nodeSettingsText[targetId]
        let parsed: any = {}
        if (raw) { try { parsed = JSON.parse(raw) } catch {} }

        let changed = false
        const assignIfEmpty = (key: string) => {
          if (parsed[key] == null || String(parsed[key]).trim() === '') {
            parsed[key] = watchPath
            changed = true
          }
        }
        if (targetType === 'converter' || targetType === 'low_res' || targetType === 'thumbnail' || targetType === 'mediainfo') {
          assignIfEmpty('inputPath')
        } else if (targetType === 'transfer') {
          assignIfEmpty('srcPath')
        }

        if (changed) setNodeSettingsText(prev => ({ ...prev, [targetId]: JSON.stringify(parsed, null, 2) }))
      } catch {}
    },
    [setEdges, nodes, edges, nodeSettingsText]
  )

  const onConnectStart = useCallback((event: any) => {
    const isShift = typeof event?.shiftKey === 'boolean' ? event.shiftKey : !!event?.nativeEvent?.shiftKey
    failureModeRef.current = isShift
  }, [])

  const onConnectEnd = useCallback(() => { failureModeRef.current = false }, [])

  const onPaneMouseMove = useCallback((event: React.MouseEvent) => { failureModeRef.current = event.shiftKey }, [])

  const onRFDragOver = useCallback((event: React.DragEvent) => {
    console.log('[WF] dragOver event triggered')
    event.preventDefault()
    ;(event as any).dataTransfer.dropEffect = 'move'
  }, [])

  const onRFDrop = useCallback((event: React.DragEvent) => {
    console.log('[WF] drop event triggered', event.dataTransfer.types, event.dataTransfer.getData('application/reactflow'), event.dataTransfer.getData('text/plain'))
    event.preventDefault()
    const type = event.dataTransfer.getData('application/reactflow') || event.dataTransfer.getData('text/plain')
    if (!type) return
    const rect = flowWrapperRef.current?.getBoundingClientRect()
    const mousePos = rect ? { x: event.clientX - rect.left, y: event.clientY - rect.top } : { x: event.clientX, y: event.clientY }
    const flowPos = projectRef.current ? projectRef.current(mousePos) : mousePos
    console.log('[WF] drop', type, flowPos)
    const service = services.find(s => s.type === type)
    if (!service) return
    const newId = `${type}-${Date.now()}`
    const newNode: Node = { 
      id: newId, 
      type: 'service', 
      position: flowPos, 
      data: { 
        label: service.label, 
        name: `${service.label} Service`, // Default name
        type: service.type, 
        color: service.color, 
        nodeId: newId, 
        onOpenSettings: openSettings,
        onNameChange: (newName: string) => handleNodeNameChange(newId, newName)
      } 
    }
    debugSetNodes((nds: any) => {
      const next = nds.concat(newNode)
      console.log('[WF] added node', newId, 'total:', next.length, 'new nodes array:', next)
      return next
    })
    // Initialize sensible defaults per type
    let defaults: any = {}
    if (type === 'watcher') defaults = applyDefaultsForWatcher({})
    if (type === 'converter') defaults = applyDefaultsForConverter({})
    if (type === 'low_res') defaults = applyDefaultsForLowRes({})
    if (type === 'transfer') defaults = applyDefaultsForTransfer({})
    if (type === 'thumbnail') defaults = applyDefaultsForThumbnail({})
    setNodeSettingsText(prev => ({ ...prev, [newId]: JSON.stringify(defaults, null, 2) }))
    lastDropPosRef.current = flowPos
  }, [setNodes])

  // Auto-force File System trigger when the start node is a watcher
  useEffect(() => {
    // A start node is a node with no incoming edges
    const nodeIds = new Set(nodes.map((n: any) => n.id))
    const targetsWithIncoming = new Set(edges.map((e: any) => e.target))
    const startNodes = nodes.filter((n: any) => nodeIds.has(n.id) && !targetsWithIncoming.has(n.id))
    const singleStart = startNodes.length === 1 ? startNodes[0] : null
    const isWatcherStart = !!singleStart && (singleStart as any).data?.type === 'watcher'
    if (isWatcherStart) {
      if (triggerType !== 'fs') setTriggerType('fs')
      if (cronText) setCronText('')
      if (!fsForced) setFsForced(true)
    } else {
      if (fsForced) setFsForced(false)
    }
  }, [nodes, edges])

  // Force modal to be wide after it renders
  useEffect(() => {
    if (show) {
      setTimeout(() => {
        const modalDialog = document.querySelector('.pamir-workflow-modal .modal-dialog')
        if (modalDialog) {
          (modalDialog as HTMLElement).style.width = '95vw'
          ;(modalDialog as HTMLElement).style.maxWidth = '95vw'
          ;(modalDialog as HTMLElement).style.height = '75vh'
          ;(modalDialog as HTMLElement).style.maxHeight = '75vh'
        }
      }, 100)
    }
  }, [show])

  // Reactive limited auto-fill: when watcher's watchPath becomes available or edges change,
  // prefill connected target nodes' input-like fields if empty.
  useEffect(() => {
    try {
      // Identify single start watcher
      const nodeIds = new Set(nodes.map((n: any) => n.id))
      const targetsWithIncoming = new Set(edges.map((e: any) => e.target))
      const startNodes = nodes.filter((n: any) => nodeIds.has(n.id) && !targetsWithIncoming.has(n.id))
      const watcher = startNodes.length === 1 && (startNodes[0] as any).data?.type === 'watcher' ? startNodes[0] : null
      if (!watcher) return

      const watcherId = String((watcher as any).id)
      let watchPath: string | undefined
      const watcherSettingsRaw = nodeSettingsText[watcherId]
      if (watcherSettingsRaw) { try { watchPath = JSON.parse(watcherSettingsRaw)?.watchPath } catch {} }
      if (!watchPath || !String(watchPath).trim()) return

      // For each success edge from watcher → target, fill target if empty
      const outgoing = edges.filter((e: any) => String(e.source) === watcherId && String(e.type || 'success') !== 'failure')
      if (outgoing.length === 0) return

      let anyChanged = false
      const nextSettings: Record<string, string> = { ...nodeSettingsText }
      for (const e of outgoing) {
        const targetId = String(e.target)
        const targetNode = nodes.find((n: any) => String(n.id) === targetId)
        const targetType = targetNode?.data?.type
        if (!targetType) continue
        const raw = nodeSettingsText[targetId]
        let parsed: any = {}
        if (raw) { try { parsed = JSON.parse(raw) } catch {} }

        const assignIfEmpty = (key: string) => {
          if (parsed[key] == null || String(parsed[key]).trim() === '') {
            parsed[key] = watchPath
            anyChanged = true
          }
        }
        if (targetType === 'converter' || targetType === 'low_res' || targetType === 'thumbnail' || targetType === 'mediainfo') {
          assignIfEmpty('inputPath')
        } else if (targetType === 'transfer') {
          assignIfEmpty('srcPath')
        }

        if (anyChanged) nextSettings[targetId] = JSON.stringify(parsed, null, 2)
      }
      if (anyChanged) setNodeSettingsText(nextSettings)
    } catch {}
  }, [nodeSettingsText, edges, nodes])

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (!show) return
      const target = event.target as HTMLElement | null
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT' || target.isContentEditable)) {
        // Do not intercept typing inside form fields
        return
      }
      if (event.key === 'Shift') failureModeRef.current = true
      if (event.key === 'Delete' || event.key === 'Backspace') {
        event.preventDefault()
        if (selectedNodeIds.length > 0 || selectedEdgeIds.length > 0) {
          debugSetNodes((ns: any) => ns.filter((n: any) => !selectedNodeIds.includes(n.id)))
          setEdges(es => es.filter(e => !selectedEdgeIds.includes(e.id) && !selectedNodeIds.includes(e.source) && !selectedNodeIds.includes(e.target)))
          setSelectedNodeIds([])
          setSelectedEdgeIds([])
        }
      }
      if (event.key === 'Escape') onHide()
      if ((event.ctrlKey || event.metaKey) && event.key === 's') { event.preventDefault(); handleSave() }
    }
    const handleKeyUp = (event: KeyboardEvent) => { if (event.key === 'Shift') failureModeRef.current = false }
    document.addEventListener('keydown', handleKeyDown)
    document.addEventListener('keyup', handleKeyUp)
    return () => { document.removeEventListener('keydown', handleKeyDown); document.removeEventListener('keyup', handleKeyUp) }
  }, [show, selectedNodeIds.length, selectedEdgeIds.length, onHide])

  const handleSave = () => {
    if (!workflowName.trim()) { alert('Please enter a workflow name'); return }
    const workflowNodes: BuilderSaveNode[] = nodes.map(node => ({ 
      id: String(node.id), 
      name: node.data.name || node.data.label, // Use custom name if available
      service_type: node.data.type, 
      on_success_node_id: null, 
      on_failure_node_id: null 
    }))
    edges.forEach(edge => {
      const sourceNode = workflowNodes.find(n => n.id === String(edge.source))
      const targetId = String(edge.target)
      if (sourceNode) {
        if (edge.type === 'success') sourceNode.on_success_node_id = targetId
        if (edge.type === 'failure') sourceNode.on_failure_node_id = targetId
      }
    })
    // attach settings and ensure names are consistent
    workflowNodes.forEach(n => {
      
      const raw = nodeSettingsText[n.id]
      if (raw && raw.trim()) {
        try { 
          const settings = JSON.parse(raw)
          n.settings = settings
          // Use name from settings if available, otherwise keep node name
          if (settings.name && settings.name.trim()) {
            n.name = settings.name.trim()
          }
        } catch { alert(`Settings for node ${n.name} is not valid JSON`); throw new Error('invalid-json') }
      }
    })
    const payload: BuilderSavePayload = { name: workflowName, path: '', config: {}, nodes: workflowNodes }
    onSave(payload)
    // store pending trigger preference so caller can create it after saving workflow id
    try {
      localStorage.setItem('pending_trigger', JSON.stringify({ type: triggerType, cron: cronText }))
    } catch {}
    onHide()
  }

  // Render settings form per type
  const renderSettingsForm = () => {
    if (!settingsModalId) return null
    const n = nodes.find(n => String(n.id) === String(settingsModalId)) as any
    const type = n?.data?.type as string
    const s = settingsDraft || {}
    const setField = (k: string, v: any) => setSettingsDraft((prev: any) => ({ ...prev, [k]: v }))

    switch (type) {
      case 'thumbnail':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Width</Form.Label><Form.Control type="number" value={s.width || ''} onChange={e => setField('width', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Height</Form.Label><Form.Control type="number" value={s.height || ''} onChange={e => setField('height', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Format</Form.Label><Form.Select value={s.format || 'webp'} onChange={e => setField('format', e.target.value)}>
              <option value="webp">WebP - Modern web format</option>
              <option value="png">PNG - Lossless quality</option>
              <option value="jpeg">JPEG - Universal compatibility</option>
              <option value="base64">Base64 - Embeddable format</option>
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Quality (0-100)</Form.Label><Form.Control type="number" value={s.quality ?? ''} onChange={e => setField('quality', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Preserve Aspect Ratio" checked={s.preserveAspectRatio !== false} onChange={e => setField('preserveAspectRatio', e.target.checked)} /></Col>
            <Col md={6}><Form.Group><Form.Label>Frame Position (seconds)</Form.Label><Form.Control type="number" value={s.framePosition ?? 0} onChange={e => setField('framePosition', Number(e.target.value))} step="0.1" /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Smart Crop" checked={!!s.smartCrop} onChange={e => setField('smartCrop', e.target.checked)} /></Col>
          </Row>
        )
      case 'transfer':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Source Path</Form.Label><InputGroup><Form.Control value={s.srcPath || ''} onChange={e => setField('srcPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('srcPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Destination Path</Form.Label><InputGroup><Form.Control value={s.destPath || ''} onChange={e => setField('destPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('destPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Overwrite" checked={!!s.overwrite} onChange={e => setField('overwrite', e.target.checked)} /></Col>
            <Col md={6}><Form.Check type="switch" label="Verify Checksum" checked={!!s.verifyChecksum} onChange={e => setField('verifyChecksum', e.target.checked)} /></Col>
            <Col md={6}><Form.Group><Form.Label>Transfer Mode</Form.Label><Form.Select value={s.transferMode || 'copy'} onChange={e => setField('transferMode', e.target.value)}><option value="copy">Copy</option><option value="move">Move</option><option value="sync">Sync</option></Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Buffer Size (MB)</Form.Label><Form.Control type="number" value={s.bufferSizeMB ?? 64} onChange={e => setField('bufferSizeMB', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Preserve Permissions" checked={s.preservePermissions !== false} onChange={e => setField('preservePermissions', e.target.checked)} /></Col>
            <Col md={6}><Form.Check type="switch" label="Multi-Threaded" checked={!!s.multiThreaded} onChange={e => setField('multiThreaded', e.target.checked)} /></Col>
            <Col md={6}><Form.Group><Form.Label>Thread Count</Form.Label><Form.Control type="number" value={s.threadCount ?? 4} onChange={e => setField('threadCount', Number(e.target.value))} min="1" max="16" disabled={!s.multiThreaded} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Chunk Size (MB)</Form.Label><Form.Control type="number" value={s.chunkSizeMB ?? 16} onChange={e => setField('chunkSizeMB', Number(e.target.value))} min="1" max="256" disabled={!s.multiThreaded} /></Form.Group></Col>
          </Row>
        )
      case 'low_res':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Input Path</Form.Label><InputGroup><Form.Control value={s.inputPath || ''} onChange={e => setField('inputPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('inputPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Output Path</Form.Label><InputGroup><Form.Control value={s.outputPath || ''} onChange={e => setField('outputPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('outputPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Container Format</Form.Label><Form.Select value={s.format || 'mp4'} onChange={e => setField('format', e.target.value)}>
              {ffmpegFormatsLoaded ? ffmpegFormats.map(f => <option key={f.code} value={f.code}>{f.code} - {f.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>CRF (0-51)</Form.Label><Form.Control type="number" value={s.crf ?? 28} onChange={e => setField('crf', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Audio Codec</Form.Label><Form.Select value={s.audioCodec || 'aac'} onChange={e => setField('audioCodec', e.target.value)}>
              {ffmpegAudioCodecsLoaded ? ffmpegAudioCodecs.map(c => <option key={c.code} value={c.code}>{c.code} - {c.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Video Codec</Form.Label><Form.Select value={s.videoCodec || 'h264'} onChange={e => setField('videoCodec', e.target.value)}>
              {ffmpegVideoCodecsLoaded ? ffmpegVideoCodecs.map(c => <option key={c.code} value={c.code}>{c.code} - {c.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Resolution</Form.Label><Form.Select value={s.resolution || '720p'} onChange={e => setField('resolution', e.target.value)}><option>480p</option><option>720p</option><option>1080p</option></Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>FPS</Form.Label><Form.Control type="number" value={s.fps ?? 30} onChange={e => setField('fps', Number(e.target.value))} /></Form.Group></Col>
          </Row>
        )
      case 'ftp':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={8}><Form.Group><Form.Label>Host</Form.Label><Form.Control value={s.host || ''} onChange={e => setField('host', e.target.value)} /></Form.Group></Col>
            <Col md={4}><Form.Group><Form.Label>Port</Form.Label><Form.Control type="number" value={s.port || 21} onChange={e => setField('port', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Username</Form.Label><Form.Control value={s.username || ''} onChange={e => setField('username', e.target.value)} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Password</Form.Label><Form.Control type="password" value={s.password || ''} onChange={e => setField('password', e.target.value)} /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Remote Path</Form.Label><Form.Control value={s.remotePath || ''} onChange={e => setField('remotePath', e.target.value)} /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Passive" checked={!!s.passive} onChange={e => setField('passive', e.target.checked)} /></Col>
            <Col md={6}><Form.Check type="switch" label="TLS" checked={!!s.tls} onChange={e => setField('tls', e.target.checked)} /></Col>
          </Row>
        )
      case 'converter':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Input Path</Form.Label><InputGroup><Form.Control value={s.inputPath || ''} onChange={e => setField('inputPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('inputPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Output Path</Form.Label><InputGroup><Form.Control value={s.outputPath || ''} onChange={e => setField('outputPath', e.target.value)} /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('outputPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Container Format</Form.Label><Form.Select value={s.format || 'mp4'} onChange={e => setField('format', e.target.value)}>
              {ffmpegFormatsLoaded ? ffmpegFormats.map(f => <option key={f.code} value={f.code}>{f.code} - {f.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>CRF (0-51)</Form.Label><Form.Control type="number" value={s.crf ?? 25} onChange={e => setField('crf', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Audio Codec</Form.Label><Form.Select value={s.audioCodec || 'aac'} onChange={e => setField('audioCodec', e.target.value)}>
              {ffmpegAudioCodecsLoaded ? ffmpegAudioCodecs.map(c => <option key={c.code} value={c.code}>{c.code} - {c.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Video Codec</Form.Label><Form.Select value={s.videoCodec || 'h264'} onChange={e => setField('videoCodec', e.target.value)}>
              {ffmpegVideoCodecsLoaded ? ffmpegVideoCodecs.map(c => <option key={c.code} value={c.code}>{c.code} - {c.description}</option>) : <option>Loading...</option>}
            </Form.Select></Form.Group></Col>
          </Row>
        )
      case 'watcher':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={12}>
              <Form.Group>
                <Form.Label>Watch Path</Form.Label>
                <InputGroup>
                  <Form.Control value={s.watchPath || ''} onChange={e => setField('watchPath', e.target.value)} placeholder="/path/to/watch" />
                  <Button variant="outline-light" onClick={async () => {
                    try {
                      const anyWindow: any = window as any
                      if (anyWindow.showDirectoryPicker) {
                        const handle = await anyWindow.showDirectoryPicker()
                        setField('watchPath', handle.name || s.watchPath || '')
                      } else {
                        // Open server-side directory picker modal
                        setFsTargetNodeId(settingsModalId)
                        setFsModalOpen(true)
                        // initial load
                        fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                          .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
                      }
                    } catch (err) {
                      console.warn('Directory pick cancelled or failed', err)
                    }
                  }}>Browse…</Button>
                </InputGroup>
              </Form.Group>
            </Col>
            <Col md={12}><Form.Group><Form.Label>Pattern</Form.Label><Form.Control value={s.pattern || ''} onChange={e => setField('pattern', e.target.value)} /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Recursive" checked={!!s.recursive} onChange={e => setField('recursive', e.target.checked)} /></Col>
            <Col md={6}><Form.Check type="switch" label="Ensure File Complete" checked={s.ensureComplete !== false} onChange={e => setField('ensureComplete', e.target.checked)} /></Col>
            <Col md={6}><Form.Group><Form.Label>Size Check Interval (ms)</Form.Label><Form.Control type="number" value={s.sizeCheckIntervalMs ?? 1000} onChange={e => setField('sizeCheckIntervalMs', Number(e.target.value))} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Stable Checks</Form.Label><Form.Control type="number" value={s.sizeStableChecks ?? 3} onChange={e => setField('sizeStableChecks', Number(e.target.value))} /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Ignore Extensions (comma separated)</Form.Label><Form.Control value={Array.isArray(s.ignoreExtensions) ? s.ignoreExtensions.join(',') : (s.ignoreExtensions || '')} onChange={e => setField('ignoreExtensions', e.target.value)} /></Form.Group></Col>
            
          </Row>
        )
      case 'database':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Database Type</Form.Label><Form.Select value={s.dbType || 'sqlite'} onChange={e => setField('dbType', e.target.value)}>
              <option value="sqlite">SQLite</option>
              <option value="postgresql">PostgreSQL</option>
              <option value="mysql">MySQL</option>
              <option value="sqlserver">SQL Server</option>
            </Form.Select></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Operation Type</Form.Label><Form.Select value={s.operationType || 'insert'} onChange={e => setField('operationType', e.target.value)}>
              <option value="insert">Insert</option>
              <option value="update">Update</option>
              <option value="delete">Delete</option>
              <option value="select">Select</option>
              <option value="execute">Execute SQL</option>
              <option value="transaction">Transaction</option>
            </Form.Select></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Connection String/Path</Form.Label><Form.Control value={s.connectionString || ''} onChange={e => setField('connectionString', e.target.value)} placeholder="sqlite:///path/to/db.sqlite or postgresql://user:pass@host:port/db" /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Table Name</Form.Label><Form.Control value={s.tableName || ''} onChange={e => setField('tableName', e.target.value)} placeholder="users, files, etc." /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Schema</Form.Label><Form.Control value={s.schema || 'public'} onChange={e => setField('schema', e.target.value)} placeholder="public, dbo, etc." /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>SQL Query (for Execute/Transaction)</Form.Label><Form.Control as="textarea" rows={3} value={s.sqlQuery || ''} onChange={e => setField('sqlQuery', e.target.value)} placeholder="SELECT * FROM table WHERE condition" disabled={!['execute', 'transaction'].includes(s.operationType)} /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Batch Size</Form.Label><Form.Control type="number" value={s.batchSize ?? 1000} onChange={e => setField('batchSize', Number(e.target.value))} min="1" max="10000" /></Form.Group></Col>
            <Col md={6}><Form.Group><Form.Label>Timeout (seconds)</Form.Label><Form.Control type="number" value={s.timeout ?? 30} onChange={e => setField('timeout', Number(e.target.value))} min="1" max="300" /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Use Connection Pooling" checked={!!s.useConnectionPooling} onChange={e => setField('useConnectionPooling', e.target.checked)} /></Col>
            <Col md={6}><Form.Check type="switch" label="Auto Commit" checked={s.autoCommit !== false} onChange={e => setField('autoCommit', e.target.checked)} /></Col>
            <Col md={6}><Form.Group><Form.Label>Max Connections</Form.Label><Form.Control type="number" value={s.maxConnections ?? 10} onChange={e => setField('maxConnections', Number(e.target.value))} min="1" max="100" disabled={!s.useConnectionPooling} /></Form.Group></Col>
            <Col md={6}><Form.Check type="switch" label="Log Queries" checked={!!s.logQueries} onChange={e => setField('logQueries', e.target.checked)} /></Col>
          </Row>
        )
      case 'mediainfo':
        return (
          <Row className="g-3">
            <Col md={12}><Form.Group><Form.Label>Service Name</Form.Label><Form.Control value={s.name || ''} onChange={e => setField('name', e.target.value)} placeholder="Enter service name" /></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Input Path</Form.Label><InputGroup><Form.Control value={s.inputPath || ''} onChange={e => setField('inputPath', e.target.value)} placeholder="/path/to/video/file" /><Button variant="outline-light" onClick={() => {
              setFsTargetNodeId(settingsModalId)
              setFsTargetField('inputPath')
              setFsModalOpen(true)
              fetch(`/fs/dirs?path=${encodeURIComponent('/')}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
            }}>Browse…</Button></InputGroup></Form.Group></Col>
            <Col md={12}><Form.Group><Form.Label>Output Format</Form.Label><Form.Select value={s.outputFormat || 'json'} onChange={e => setField('outputFormat', e.target.value)}>
              <option value="json">JSON - Structured data</option>
              <option value="xml">XML - MediaInfo format</option>
              <option value="text">Text - Human readable</option>
              <option value="csv">CSV - Spreadsheet format</option>
            </Form.Select></Form.Group></Col>
            
            <Col md={12}><hr className="my-3" /></Col>
            <Col md={12}><h6>General Metadata</h6></Col>
            <Col md={6}><Form.Check type="checkbox" label="Format" checked={s.metadataFields?.includes('format') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'format'] : (s.metadataFields || []).filter((f: string) => f !== 'format'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Duration" checked={s.metadataFields?.includes('duration') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'duration'] : (s.metadataFields || []).filter((f: string) => f !== 'duration'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="File Size" checked={s.metadataFields?.includes('fileSize') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'fileSize'] : (s.metadataFields || []).filter((f: string) => f !== 'fileSize'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Bit Rate" checked={s.metadataFields?.includes('bitRate') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'bitRate'] : (s.metadataFields || []).filter((f: string) => f !== 'bitRate'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Title" checked={s.metadataFields?.includes('title') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'title'] : (s.metadataFields || []).filter((f: string) => f !== 'title'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Artist" checked={s.metadataFields?.includes('artist') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'artist'] : (s.metadataFields || []).filter((f: string) => f !== 'artist'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Album" checked={s.metadataFields?.includes('album') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'album'] : (s.metadataFields || []).filter((f: string) => f !== 'album'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Genre" checked={s.metadataFields?.includes('genre') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'genre'] : (s.metadataFields || []).filter((f: string) => f !== 'genre'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Year" checked={s.metadataFields?.includes('year') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'year'] : (s.metadataFields || []).filter((f: string) => f !== 'year'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Comment" checked={s.metadataFields?.includes('comment') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'comment'] : (s.metadataFields || []).filter((f: string) => f !== 'comment'))} /></Col>
            
            <Col md={12}><hr className="my-3" /></Col>
            <Col md={12}><h6>Video Metadata</h6></Col>
            <Col md={6}><Form.Check type="checkbox" label="Video Codec" checked={s.metadataFields?.includes('videoCodec') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'videoCodec'] : (s.metadataFields || []).filter((f: string) => f !== 'videoCodec'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Resolution" checked={s.metadataFields?.includes('resolution') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'resolution'] : (s.metadataFields || []).filter((f: string) => f !== 'resolution'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Width" checked={s.metadataFields?.includes('width') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'width'] : (s.metadataFields || []).filter((f: string) => f !== 'width'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Height" checked={s.metadataFields?.includes('height') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'height'] : (s.metadataFields || []).filter((f: string) => f !== 'height'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Frame Rate" checked={s.metadataFields?.includes('frameRate') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'frameRate'] : (s.metadataFields || []).filter((f: string) => f !== 'frameRate'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Aspect Ratio" checked={s.metadataFields?.includes('aspectRatio') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'aspectRatio'] : (s.metadataFields || []).filter((f: string) => f !== 'aspectRatio'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Color Space" checked={s.metadataFields?.includes('colorSpace') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'colorSpace'] : (s.metadataFields || []).filter((f: string) => f !== 'colorSpace'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Bit Depth" checked={s.metadataFields?.includes('bitDepth') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'bitDepth'] : (s.metadataFields || []).filter((f: string) => f !== 'bitDepth'))} /></Col>
            
            <Col md={12}><hr className="my-3" /></Col>
            <Col md={12}><h6>Audio Metadata</h6></Col>
            <Col md={6}><Form.Check type="checkbox" label="Audio Codec" checked={s.metadataFields?.includes('audioCodec') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'audioCodec'] : (s.metadataFields || []).filter((f: string) => f !== 'audioCodec'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Audio Channels" checked={s.metadataFields?.includes('audioChannels') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'audioChannels'] : (s.metadataFields || []).filter((f: string) => f !== 'audioChannels'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Audio Sample Rate" checked={s.metadataFields?.includes('audioSampleRate') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'audioSampleRate'] : (s.metadataFields || []).filter((f: string) => f !== 'audioSampleRate'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Audio Bit Rate" checked={s.metadataFields?.includes('audioBitRate') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'audioBitRate'] : (s.metadataFields || []).filter((f: string) => f !== 'audioBitRate'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Audio Language" checked={s.metadataFields?.includes('audioLanguage') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'audioLanguage'] : (s.metadataFields || []).filter((f: string) => f !== 'audioLanguage'))} /></Col>
            
            <Col md={12}><hr className="my-3" /></Col>
            <Col md={12}><h6>Image Metadata</h6></Col>
            <Col md={6}><Form.Check type="checkbox" label="Image Format" checked={s.metadataFields?.includes('imageFormat') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'imageFormat'] : (s.metadataFields || []).filter((f: string) => f !== 'imageFormat'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Image Width" checked={s.metadataFields?.includes('imageWidth') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'imageWidth'] : (s.metadataFields || []).filter((f: string) => f !== 'imageWidth'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Image Height" checked={s.metadataFields?.includes('imageHeight') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'imageHeight'] : (s.metadataFields || []).filter((f: string) => f !== 'imageHeight'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Color Profile" checked={s.metadataFields?.includes('colorProfile') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'colorProfile'] : (s.metadataFields || []).filter((f: string) => f !== 'colorProfile'))} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="DPI" checked={s.metadataFields?.includes('dpi') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'dpi'] : (s.metadataFields || []).filter((f: string) => f !== 'dpi'))} /></Col>
            
            <Col md={12}><hr className="my-3" /></Col>
            <Col md={12}><h6>Advanced Options</h6></Col>
            <Col md={6}><Form.Check type="checkbox" label="Include All Available Fields" checked={s.metadataFields?.includes('*') !== false} onChange={e => setField('metadataFields', e.target.checked ? ['*'] : [])} /></Col>
            <Col md={6}><Form.Check type="checkbox" label="Include Raw MediaInfo Output" checked={s.metadataFields?.includes('raw') !== false} onChange={e => setField('metadataFields', e.target.checked ? [...(s.metadataFields || []), 'raw'] : (s.metadataFields || []).filter((f: string) => f !== 'raw'))} /></Col>
          </Row>
        )
      default:
        return <div>No settings for this service.</div>
    }
  }

  const handleSettingsSave = () => {
    if (!settingsModalId) return
    let draft = settingsDraft || {}
    // Validate and normalize by type
    if (settingsType === 'watcher') {
      draft = applyDefaultsForWatcher(draft)
      if (!draft.watchPath || typeof draft.watchPath !== 'string') { alert('Watcher: watchPath is required'); return }
      if (draft.ensureComplete) {
        if (typeof draft.sizeCheckIntervalMs !== 'number' || draft.sizeCheckIntervalMs <= 0) { alert('Watcher: sizeCheckIntervalMs must be > 0'); return }
        if (typeof draft.sizeStableChecks !== 'number' || draft.sizeStableChecks <= 0) { alert('Watcher: sizeStableChecks must be > 0'); return }
      }
      if (typeof draft.ignoreExtensions === 'string') {
        draft.ignoreExtensions = draft.ignoreExtensions.split(',').map((x: string) => x.trim()).filter((x: string) => x)
      }
    } else if (settingsType === 'converter') {
      draft = applyDefaultsForConverter(draft)
      if (!draft.inputPath) { alert('Converter: input path is required'); return }
      if (!draft.outputPath) { alert('Converter: output path is required'); return }
      if (typeof draft.crf === 'string') draft.crf = Number(draft.crf)
      if (!(draft.crf >= 0 && draft.crf <= 51)) { alert('Converter: CRF must be between 0 and 51'); return }
    } else if (settingsType === 'low_res') {
      draft = applyDefaultsForLowRes(draft)
      if (!draft.inputPath) { alert('Low Res: input path is required'); return }
      if (!draft.outputPath) { alert('Low Res: output path is required'); return }
      if (typeof draft.crf === 'string') draft.crf = Number(draft.crf)
      if (!(draft.crf >= 0 && draft.crf <= 51)) { alert('Low Res: CRF must be between 0 and 51'); return }
    } else if (settingsType === 'transfer') {
      draft = applyDefaultsForTransfer(draft)
      if (!draft.srcPath) { alert('Transfer: source path is required'); return }
      if (!draft.destPath) { alert('Transfer: destination path is required'); return }
      if (typeof draft.multiThreaded === 'string') draft.multiThreaded = Boolean(draft.multiThreaded)
      if (typeof draft.threadCount === 'string') draft.threadCount = Number(draft.threadCount)
      if (typeof draft.chunkSizeMB === 'string') draft.chunkSizeMB = Number(draft.chunkSizeMB)
      if (typeof draft.bufferSizeMB === 'string') draft.bufferSizeMB = Number(draft.bufferSizeMB)
    } else if (settingsType === 'thumbnail') {
      draft = applyDefaultsForThumbnail(draft)
      if (typeof draft.width === 'string') draft.width = Number(draft.width)
      if (typeof draft.height === 'string') draft.height = Number(draft.height)
      if (typeof draft.quality === 'string') draft.quality = Number(draft.quality)
      if (typeof draft.framePosition === 'string') draft.framePosition = Number(draft.framePosition)
    } else if (settingsType === 'ftp') {
      draft = applyDefaultsForFtp(draft)
      if (!draft.host || typeof draft.host !== 'string') { alert('FTP: host is required'); return }
      if (!draft.username || typeof draft.username !== 'string') { alert('FTP: username is required'); return }
      if (!draft.password || typeof draft.password !== 'string') { alert('FTP: password is required'); return }
    } else if (settingsType === 'mediainfo') {
      draft = applyDefaultsForMediaInfo(draft)
      if (!draft.inputPath || typeof draft.inputPath !== 'string') { alert('MediaInfo: input path is required'); return }
      if (!Array.isArray(draft.metadataFields) || draft.metadataFields.length === 0) { alert('MediaInfo: at least one metadata field must be selected'); return }
    } else if (settingsType === 'database') {
      draft = applyDefaultsForDatabase(draft)
      if (!draft.connectionString || typeof draft.connectionString !== 'string') { alert('Database: connection string is required'); return }
      if (['insert', 'update', 'delete', 'select'].includes(draft.operationType) && (!draft.tableName || typeof draft.tableName !== 'string')) { alert('Database: table name is required for insert/update/delete/select operations'); return }
      if (['execute', 'transaction'].includes(draft.operationType) && (!draft.sqlQuery || typeof draft.sqlQuery !== 'string')) { alert('Database: SQL query is required for execute/transaction operations'); return }
      if (typeof draft.batchSize === 'string') draft.batchSize = Number(draft.batchSize)
      if (typeof draft.timeout === 'string') draft.timeout = Number(draft.timeout)
      if (typeof draft.maxConnections === 'string') draft.maxConnections = Number(draft.maxConnections)
    }
    // Update node name in canvas if it changed
    if (draft.name && draft.name !== nodes.find(n => String(n.id) === String(settingsModalId))?.data?.name) {
      debugSetNodes((nds: any) => 
        nds.map((n: any) => 
          String(n.id) === String(settingsModalId)
            ? { ...n, data: { ...n.data, name: draft.name } }
            : n
        )
      )
    }
    
    setNodeSettingsText(prev => ({ ...prev, [settingsModalId]: JSON.stringify(draft, null, 2) }))
    setSettingsModalId(null)
  }

  const handleSelectionChange = useCallback(({ nodes: ns, edges: es }: any) => {
    const nodeIds = ns.map((n: any) => n.id)
    const edgeIds = es.map((e: any) => e.id)
    setSelectedNodeIds(prev => (idsEqual(prev, nodeIds) ? prev : nodeIds))
    setSelectedEdgeIds(prev => (idsEqual(prev, edgeIds) ? prev : edgeIds))
  }, [])

  // Global mouse event listeners for dragging
  useEffect(() => {
    if (isDragging) {
      const handleGlobalMouseMove = (e: MouseEvent) => {
        e.preventDefault()
        const newX = e.clientX - dragOffset.x
        const newY = e.clientY - dragOffset.y
        
        // Keep modal within viewport bounds
        const maxX = window.innerWidth - 500 // Approximate modal width
        const maxY = window.innerHeight - 400 // Approximate modal height
        
        setModalPosition({
          x: Math.max(-100, Math.min(newX, maxX)),
          y: Math.max(-100, Math.min(newY, maxY))
        })
      }

      const handleGlobalMouseUp = () => {
        setIsDragging(false)
      }

      document.addEventListener('mousemove', handleGlobalMouseMove, { passive: false })
      document.addEventListener('mouseup', handleGlobalMouseUp)

      return () => {
        document.removeEventListener('mousemove', handleGlobalMouseMove)
        document.removeEventListener('mouseup', handleGlobalMouseUp)
      }
    }
  }, [isDragging, dragOffset])

  // Re-run workflow loading when initial prop changes
  useEffect(() => {
    console.log('[DEBUG] Second useEffect - show:', show, 'initial:', !!initial, 'initial data:', initial)
    if (show && initial) {
      console.log('[DEBUG] Initial prop changed, reloading workflow:', initial)
      const newNodes = initial.rfNodes || []
      const newEdges = initial.rfEdges || []
      console.log('[DEBUG] Setting nodes:', newNodes.length, 'edges:', newEdges.length)
      debugSetNodes(newNodes)
      setEdges(newEdges)
      setWorkflowName(initial.name || '')
      if (initial.nodeSettings) {
        setNodeSettingsText(initial.nodeSettings)
      }
    }
  }, [show, initial])

  return (
    <div style={{ 
      position: 'fixed',
      top: '80px', // Below navbar
      left: 0,
      right: 0,
      bottom: 0,
      background: '#1a1d2e',
      zIndex: 1050,
      display: 'flex',
      flexDirection: 'column',
      width: '100vw',
      height: 'calc(100vh - 80px)'
    }}>
      {/* Header */}
      <div className="bg-dark text-light border-bottom border-secondary p-3" style={{ flexShrink: 0 }}>
        <div className="d-flex align-items-center justify-content-between">
          <div className="d-flex align-items-center">
            <img src="/logo.svg" alt="Pamir" height="30" className="me-2 workflow-builder-header-logo" />
            <h4 className="mb-0">Pamir Workflow Builder</h4>
          </div>
          <div className="d-flex gap-2">
            <Button variant="outline-light" onClick={onHide}>Cancel</Button>
            <Button onClick={handleSave} disabled={!workflowName.trim()}>Save Workflow</Button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-grow-1" style={{ display: 'flex', overflow: 'hidden', height: 'calc(100vh - 140px)' }}>
        <div style={{ display: 'flex', height: '100%', width: '100%' }}>
          {/* Sidebar */}
          <div style={{ width: '250px', background: '#2a2f42', padding: '20px', borderRight: '1px solid #444', flexShrink: 0, overflowY: 'auto', height: '100%' }}>
            <h5 className="mb-3">Pamir Service Types</h5>
            {services.map((service) => (
              <div key={service.type} draggable onDragStart={(event) => { 
                console.log('[WF] dragStart for service:', service.type);
                event.dataTransfer.setData('application/reactflow', service.type); 
                event.dataTransfer.setData('text/plain', service.type); 
                event.dataTransfer.effectAllowed = 'move' 
              }}
                   style={{ background: service.color, padding: '10px', margin: '10px 0', borderRadius: '5px', cursor: 'grab', color: 'white', textAlign: 'center' }}>
                {service.label}
              </div>
            ))}

            <div className="mt-4 p-3 bg-dark border border-secondary rounded">
              <Form.Group>
                <Form.Label>Pamir Workflow Name</Form.Label>
                <Form.Control value={workflowName} onKeyDown={(e) => e.stopPropagation()} onKeyUp={(e) => e.stopPropagation()} onChange={(e) => setWorkflowName(e.target.value)} placeholder="Enter workflow name" />
              </Form.Group>
            </div>

            <div className="mt-3 p-3 bg-dark border border-secondary rounded">
              <Form.Group>
                <Form.Label>Pamir Trigger</Form.Label>
                <Form.Select
                  value={triggerType}
                  onChange={(e) => setTriggerType(e.target.value as any)}
                  disabled={fsForced}
                  className={fsForced ? 'bg-dark text-light' : undefined}
                  style={fsForced ? { backgroundColor: '#2a2f42', color: '#fff', opacity: 1 } : undefined}
                >
                  <option value="user">User action</option>
                  <option value="schedule">Schedule (cron)</option>
                  <option value="fs">File system event</option>
                </Form.Select>
              </Form.Group>
              {triggerType === 'schedule' && !fsForced && (
                <Form.Group className="mt-2">
                  <Form.Label>Cron</Form.Label>
                  <Form.Control value={cronText} onChange={(e) => setCronText(e.target.value)} placeholder="*/5 * * * *" />
                </Form.Group>
              )}
            </div>

            <div className="mt-4 p-3 bg-dark border border-secondary rounded">
              <h6>Pamir Tips:</h6>
              <small>
                <div>• Drag a service to the canvas (subsequent drops default a bit to the right)</div>
                <div>• Click a node's ⚙️ to edit settings</div>
                <div>• Drag from right handle to left handle to connect</div>
                <div>• Hold <kbd>Shift</kbd> while connecting to create a <span style={{ color: '#dc3545' }}>red (failure)</span> arrow</div>
                <div>• Default connection is <span style={{ color: '#28a745' }}>green (success)</span></div>
              </small>
            </div>
          </div>

          {/* Canvas */}
          <div 
            style={{ flex: 1, height: '100%', position: 'relative' }} 
            ref={flowWrapperRef}
            onDragOver={onRFDragOver}
            onDrop={onRFDrop}
          >
            <ReactFlow
              onInit={(instance) => { projectRef.current = instance.project }}
              nodes={nodes}
              edges={edges}
              onNodesChange={debugOnNodesChange}
              onEdgesChange={onEdgesChange}
              onConnectStart={onConnectStart}
              onConnectEnd={onConnectEnd}
              onConnect={onConnect}

              onPaneMouseMove={onPaneMouseMove}
              nodeTypes={nodeTypes}
              edgeTypes={edgeTypes}
              onSelectionChange={handleSelectionChange}
              fitView
              deleteKeyCode="Delete"
              proOptions={{ hideAttribution: true }}
            >
              <Controls />
              <Background />
              <defs>
                <marker id="success-arrow" viewBox="0 0 10 10" refX="5" refY="3" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M0,0 L0,6 L9,3 z" fill="#28a745" />
                </marker>
                <marker id="failure-arrow" viewBox="0 0 10 10" refX="5" refY="3" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M0,0 L0,6 L9,3 z" fill="#dc3545" />
                </marker>
              </defs>
            </ReactFlow>
          </div>
        </div>
      </div>

      {/* Settings Modal */}
      <Modal 
        show={!!settingsModalId} 
        onHide={() => setSettingsModalId(null)} 
        centered={modalPosition.x === 0 && modalPosition.y === 0}
        data-bs-theme="dark"
        style={{
          transform: modalPosition.x !== 0 || modalPosition.y !== 0 ? `translate(${modalPosition.x}px, ${modalPosition.y}px)` : undefined,
          transition: isDragging ? 'none' : 'transform 0.1s ease',
          position: modalPosition.x !== 0 || modalPosition.y !== 0 ? 'fixed' : undefined
        }}
      >
        <Modal.Header 
          closeButton 
          className="bg-dark text-light border-secondary"
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          style={{ cursor: isDragging ? 'grabbing' : 'grab' }}
        >
          <Modal.Title>
            {settingsType ? `${settingsType.charAt(0).toUpperCase() + settingsType.slice(1).replace('_', ' ')} Settings` : 'Service Settings'}
            {/* Debug: settingsType="{settingsType}" */}
          </Modal.Title>
        </Modal.Header>
        <Modal.Body className="bg-dark text-light">
          {renderSettingsForm()}
        </Modal.Body>
        <Modal.Footer className="bg-dark border-secondary">
          <Button variant="secondary" onClick={() => setSettingsModalId(null)}>Cancel</Button>
          <Button onClick={handleSettingsSave}>Save</Button>
        </Modal.Footer>
      </Modal>

      {/* Server-side Directory Picker Modal */}
      <Modal show={fsModalOpen} onHide={() => setFsModalOpen(false)} centered data-bs-theme="dark">
        <Modal.Header closeButton className="bg-dark text-light border-secondary">
          <Modal.Title>Select Pamir Directory</Modal.Title>
        </Modal.Header>
        <Modal.Body className="bg-dark text-light">
          <div className="d-flex align-items-center justify-content-between mb-2">
            <div><small>Current: {fsPath}</small></div>
            <div>
              <Button size="sm" variant="outline-light" disabled={!fsParent} onClick={() => {
                if (!fsParent) return
                fetch(`/fs/dirs?path=${encodeURIComponent(fsParent)}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                  .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems((d.dirs || []).filter((x: any) => !String(x.name || '').startsWith('.'))) })
              }}>Up</Button>
            </div>
          </div>
          <div className="d-grid gap-2">
            {fsItems.map(item => (
              <Button key={item.path} variant="outline-light" onClick={() => {
                fetch(`/fs/dirs?path=${encodeURIComponent(item.path)}`, { headers: { Authorization: `Bearer ${localStorage.getItem('token') || ''}` } })
                  .then(r => r.json()).then(d => { setFsPath(d.path); setFsParent(d.parent); setFsItems(d.dirs || []) })
              }}>{item.name}</Button>
            ))}
            {fsItems.length === 0 && <div className="text-secondary"><small>No subdirectories</small></div>}
          </div>
        </Modal.Body>
        <Modal.Footer className="bg-dark border-secondary">
          <Button variant="secondary" onClick={() => setFsModalOpen(false)}>Cancel</Button>
          <Button onClick={() => {
            if (settingsModalId) {
              if (fsTargetField) {
                const next = { ...(settingsDraft || {}) }
                ;(next as any)[fsTargetField] = fsPath
                // choose defaults based on type for consistent normalization
                let normalized = next
                if (settingsType === 'watcher') normalized = applyDefaultsForWatcher(next)
                if (settingsType === 'converter') normalized = applyDefaultsForConverter(next)
                if (settingsType === 'low_res') normalized = applyDefaultsForLowRes(next)
                if (settingsType === 'transfer') normalized = applyDefaultsForTransfer(next)
                if (settingsType === 'thumbnail') normalized = applyDefaultsForThumbnail(next)
                setNodeSettingsText(prev => ({ ...prev, [settingsModalId]: JSON.stringify(normalized, null, 2) }))
                setSettingsDraft(normalized)
              } else if (settingsType === 'watcher') {
                setNodeSettingsText(prev => ({ ...prev, [settingsModalId]: JSON.stringify(applyDefaultsForWatcher({ ...(settingsDraft || {}), watchPath: fsPath }), null, 2) }))
                setSettingsDraft((prev: any) => ({ ...(prev || {}), watchPath: fsPath }))
              }
            }
            setFsModalOpen(false)
            setFsTargetField(null)
          }}>Select</Button>
        </Modal.Footer>
      </Modal>
    </div>
  )
}
