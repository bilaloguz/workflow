import React, { useState, useEffect } from 'react';
import { Card, Form, Button, Badge, Tabs, Tab, Container, Row, Col, Spinner } from 'react-bootstrap';
import { api } from '../../shared/api';

interface LogEntry {
  id: number;
  timestamp: string;
  execution_id?: string;
  workflow_id?: number;
  node_id?: number;
  service_type?: string;
  level: string;
  message: string;
  details: Record<string, any>;
  user_id?: number;
}

interface LogStatistics {
  total_logs: number;
  level_distribution: Record<string, number>;
  service_distribution: Record<string, number>;
  time_range: {
    start: string;
    end: string;
    hours: number;
  };
}

const LogsPage: React.FC = () => {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [statistics, setStatistics] = useState<LogStatistics | null>(null);
  const [filteredLogs, setFilteredLogs] = useState<LogEntry[]>([]);
  
  // Filter states
  const [selectedLevel, setSelectedLevel] = useState<string>('all');
  const [selectedService, setSelectedService] = useState<string>('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [timeRange, setTimeRange] = useState<number>(24);
  const [loading, setLoading] = useState(false);
  const [logLevels, setLogLevels] = useState<string[]>([]);
  const [serviceTypes, setServiceTypes] = useState<string[]>([]);

  useEffect(() => {
    // initial load
    loadOptions();
    loadLogs();
    loadStatistics();
  }, []);

  useEffect(() => {
    // refetch from server when filters/time range change
    loadLogs();
    loadStatistics();
  }, [selectedLevel, selectedService, timeRange]);

  useEffect(() => {
    applyFilters();
  }, [logs, searchTerm]);

  const loadDummyData = () => {
    // Simple dummy data
    const dummyLogs: LogEntry[] = [
      {
        id: 1,
        timestamp: new Date(Date.now() - 1000 * 60 * 5).toISOString(),
        execution_id: 'exec_001',
        workflow_id: 1,
        node_id: 1,
        service_type: 'thumbnail',
        level: 'info',
        message: 'Thumbnail service started processing video file',
        details: { input_file: '/videos/sample.mp4' },
        user_id: 1
      },
      {
        id: 2,
        timestamp: new Date(Date.now() - 1000 * 60 * 4).toISOString(),
        execution_id: 'exec_001',
        workflow_id: 1,
        node_id: 1,
        service_type: 'thumbnail',
        level: 'info',
        message: 'FFmpeg command executed successfully',
        details: { duration: '2.3s' },
        user_id: 1
      },
      {
        id: 3,
        timestamp: new Date(Date.now() - 1000 * 60 * 3).toISOString(),
        execution_id: 'exec_002',
        workflow_id: 2,
        node_id: 1,
        service_type: 'mediainfo',
        level: 'info',
        message: 'MediaInfo service analyzing video file',
        details: { file_path: '/videos/documentary.mp4' },
        user_id: 2
      },
      {
        id: 4,
        timestamp: new Date(Date.now() - 1000 * 60 * 2).toISOString(),
        execution_id: 'exec_003',
        workflow_id: 3,
        node_id: 1,
        service_type: 'converter',
        level: 'error',
        message: 'FFmpeg conversion failed: unsupported codec',
        details: { error_code: 1, suggestion: 'Use H.264 instead' },
        user_id: 1
      },
      {
        id: 5,
        timestamp: new Date(Date.now() - 1000 * 60 * 1).toISOString(),
        execution_id: 'exec_003',
        workflow_id: 3,
        node_id: 1,
        service_type: 'converter',
        level: 'info',
        message: 'Retrying conversion with H.264 codec',
        details: { new_codec: 'H.264' },
        user_id: 1
      }
    ];

    setLogs(dummyLogs);
    setFilteredLogs(dummyLogs);

    // Simple statistics
    const dummyStats: LogStatistics = {
      total_logs: 5,
      level_distribution: {
        info: 4,
        error: 1
      },
      service_distribution: {
        thumbnail: 2,
        mediainfo: 1,
        converter: 2
      },
      time_range: {
        start: new Date(Date.now() - 1000 * 60 * 60 * 24).toISOString(),
        end: new Date().toISOString(),
        hours: 24
      }
    };

    setStatistics(dummyStats);
  };

  const loadOptions = async () => {
    try {
      const [levelsRes, servicesRes] = await Promise.all([
        api.get('/logs/levels'),
        api.get('/logs/service-types')
      ]);
      setLogLevels(levelsRes.data.levels || []);
      setServiceTypes(servicesRes.data.service_types || []);
    } catch (e) {
      // fallback minimal presets
      setLogLevels(['debug', 'info', 'warning', 'error', 'critical']);
      setServiceTypes(['thumbnail', 'transfer', 'low_res', 'ftp', 'converter', 'watcher', 'database', 'mediainfo']);
    }
  };

  const loadLogs = async () => {
    setLoading(true);
    try {
      const params: any = { hours: timeRange, limit: 1000 };
      if (selectedLevel !== 'all') params.level = selectedLevel;
      if (selectedService !== 'all') params.service_type = selectedService;
      const res = await api.get('/logs/', { params });
      setLogs(res.data || []);
    } catch (e) {
      // fallback to dummy data only if nothing loaded yet
      if (logs.length === 0) loadDummyData();
    } finally {
      setLoading(false);
    }
  };

  const loadStatistics = async () => {
    try {
      const res = await api.get('/logs/statistics', { params: { hours: timeRange } });
      const data = res.data || {};
      const nowIso = new Date().toISOString();
      const startIso = new Date(Date.now() - 1000 * 60 * 60 * timeRange).toISOString();
      const safeStats: LogStatistics = {
        total_logs: typeof data.total_logs === 'number' ? data.total_logs : 0,
        level_distribution: data.level_distribution || {},
        service_distribution: data.service_distribution || {},
        time_range: data.time_range || { start: startIso, end: nowIso, hours: timeRange }
      };
      setStatistics(safeStats);
    } catch (e) {
      // keep existing statistics (possibly dummy)
    }
  };

  const applyFilters = () => {
    // server already filtered by level/service; apply client-side search
    let filtered = [...logs];
    if (searchTerm) {
      filtered = filtered.filter(log =>
        (log.message && log.message.toLowerCase().includes(searchTerm.toLowerCase())) ||
        (log.execution_id && log.execution_id.toLowerCase().includes(searchTerm.toLowerCase())) ||
        (log.service_type && log.service_type.toLowerCase().includes(searchTerm.toLowerCase()))
      );
    }
    setFilteredLogs(filtered);
  };

  const getLevelColor = (level?: string) => {
    const normalized = (level || 'info').toLowerCase();
    switch (normalized) {
      case 'error':
        return 'danger';
      case 'warning':
        return 'warning';
      case 'info':
        return 'info';
      default:
        return 'secondary';
    }
  };

  const formatTimestamp = (timestamp: any) => {
    if (!timestamp && timestamp !== 0) return '—';
    let date: Date | null = null;

    if (typeof timestamp === 'number') {
      const ms = timestamp < 1e12 ? timestamp * 1000 : timestamp;
      date = new Date(ms);
    } else if (typeof timestamp === 'string') {
      const trimmed = timestamp.trim();
      // pure numeric string
      if (/^\d+$/.test(trimmed)) {
        let n = Number(trimmed);
        if (n < 1e12) n *= 1000;
        date = new Date(n);
      } else {
        let s = trimmed;
        // normalize space-separated to ISO
        if (s.includes(' ') && !s.includes('T')) s = s.replace(' ', 'T');
        // if no timezone info, assume UTC
        if (!/[zZ]$|[+-]\d{2}:?\d{2}$/.test(s)) s += 'Z';
        date = new Date(s);
      }
    }

    if (!date || isNaN(date.getTime())) return '—';
    return date.toLocaleString();
  };

  return (
    <Container className="py-4">
      <Row className="mb-4">
        <Col>
          <h1 className="h2">System Logs</h1>
        </Col>
      </Row>

      <Tabs defaultActiveKey="logs" className="mb-4">
        <Tab eventKey="logs" title="Logs">
          {/* Filters */}
          <Card className="mb-4 bg-dark text-light">
            <Card.Header className="bg-dark text-light">
              <h5 className="mb-0 text-light">Filters</h5>
            </Card.Header>
            <Card.Body className="text-light">
              <Row>
                <Col md={4}>
                  <Form.Group className="mb-3">
                    <Form.Label className="text-light">Log Level</Form.Label>
                    <Form.Select value={selectedLevel} onChange={(e) => setSelectedLevel(e.target.value)}>
                      <option value="all">All Levels</option>
                      {logLevels.map(lvl => (
                        <option key={lvl} value={lvl}>{lvl.charAt(0).toUpperCase() + lvl.slice(1)}</option>
                      ))}
                    </Form.Select>
                  </Form.Group>
                </Col>
                <Col md={4}>
                  <Form.Group className="mb-3">
                    <Form.Label className="text-light">Service Type</Form.Label>
                    <Form.Select value={selectedService} onChange={(e) => setSelectedService(e.target.value)}>
                      <option value="all">All Services</option>
                      {serviceTypes.map(st => (
                        <option key={st} value={st}>{st}</option>
                      ))}
                    </Form.Select>
                  </Form.Group>
                </Col>
                <Col md={4}>
                  <Form.Group className="mb-3">
                    <Form.Label className="text-light">Search</Form.Label>
                    <Form.Control
                      type="text"
                      placeholder="Search logs..."
                      value={searchTerm}
                      onChange={(e) => setSearchTerm(e.target.value)}
                    />
                  </Form.Group>
                </Col>
              </Row>
            </Card.Body>
          </Card>

          {/* Logs Display */}
          <Card className="bg-dark text-light">
            <Card.Header className="bg-dark text-light">
              <h5 className="mb-0 text-light">Logs ({filteredLogs.length} of {logs.length})</h5>
            </Card.Header>
            <Card.Body className="text-light" style={{ maxHeight: '600px', overflowY: 'auto' }}>
              {loading && (
                <div className="d-flex justify-content-center align-items-center py-4">
                  <Spinner animation="border" role="status" variant="light" size="sm" className="me-2" />
                  <span>Loading logs...</span>
                </div>
              )}
              {!loading && filteredLogs.length === 0 && (
                <div className="text-center py-4 text-light-50">No logs found for current filters.</div>
              )}
              {!loading && filteredLogs.map((log) => {
                const detailsObj: any = (log as any)?.details ?? {};
                const hasDetails = detailsObj && typeof detailsObj === 'object' && Object.keys(detailsObj).length > 0;
                return (
                <div key={log.id} className="border rounded p-3 mb-3 bg-dark">
                  <div className="d-flex justify-content-between align-items-start mb-2">
                    <div className="d-flex gap-2 align-items-center">
                      <Badge bg={getLevelColor(log.level)}>
                        {(log.level || 'info').toUpperCase()}
                      </Badge>
                      {log.service_type && (
                        <Badge bg="secondary">{log.service_type}</Badge>
                      )}
                      {log.execution_id && (
                        <Badge bg="info" className="font-monospace">
                          {log.execution_id}
                        </Badge>
                      )}
                    </div>
                    <small className="text-light">
                      {formatTimestamp(log.timestamp)}
                    </small>
                  </div>
                  
                  <p className="mb-2 text-light">{log.message}</p>
                  
                  <div className="d-flex gap-3 text-light small">
                    {log.workflow_id && (
                      <span>Workflow: {log.workflow_id}</span>
                    )}
                    {log.node_id && (
                      <span>Node: {log.node_id}</span>
                    )}
                    {log.user_id && (
                      <span>User: {log.user_id}</span>
                    )}
                  </div>

                  {hasDetails && (
                    <details className="mt-2">
                      <summary className="cursor-pointer text-light">
                        Show Details
                      </summary>
                      <pre className="mt-2 p-2 bg-light rounded small text-dark" style={{ fontSize: '0.75rem' }}>
                        {JSON.stringify(detailsObj, null, 2)}
                      </pre>
                    </details>
                  )}
                </div>
                );
              })}
            </Card.Body>
          </Card>
        </Tab>

        <Tab eventKey="statistics" title="Statistics">
          {statistics && (
            <Row>
              <Col md={4}>
                <Card className="bg-dark text-light">
                  <Card.Header className="bg-dark text-light">
                    <h5 className="mb-0 text-light">Total Logs</h5>
                  </Card.Header>
                  <Card.Body className="text-light">
                    <div className="h1 text-light">{statistics.total_logs}</div>
                    <p className="text-light">
                      Last {(statistics.time_range?.hours ?? timeRange)} hours
                    </p>
                  </Card.Body>
                </Card>
              </Col>

              <Col md={4}>
                <Card className="bg-dark text-light">
                  <Card.Header className="bg-dark text-light">
                    <h5 className="mb-0 text-light">Log Levels</h5>
                  </Card.Header>
                  <Card.Body className="text-light">
                    {Object.entries(statistics.level_distribution || {}).map(([level, count]) => (
                      <div key={level} className="d-flex justify-content-between align-items-center mb-2">
                        <Badge bg={getLevelColor(level)}>
                          {level.toUpperCase()}
                        </Badge>
                        <span className="fw-bold text-light">{count}</span>
                      </div>
                    ))}
                  </Card.Body>
                </Card>
              </Col>

              <Col md={4}>
                <Card className="bg-dark text-light">
                  <Card.Header className="bg-dark text-light">
                    <h5 className="mb-0 text-light">Service Types</h5>
                  </Card.Header>
                  <Card.Body className="text-light">
                    {Object.entries(statistics.service_distribution || {}).map(([service, count]) => (
                      <div key={service} className="d-flex justify-content-between align-items-center mb-2">
                        <span className="small text-light">{service}</span>
                        <span className="fw-bold text-light">{count}</span>
                      </div>
                    ))}
                  </Card.Body>
                </Card>
              </Col>
            </Row>
          )}
        </Tab>
      </Tabs>
    </Container>
  );
};

export default LogsPage;
