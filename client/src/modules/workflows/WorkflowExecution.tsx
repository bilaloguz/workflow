import React, { useState, useEffect } from 'react';
import { Button, Card, Form, Alert, Spinner, ProgressBar, Badge } from 'react-bootstrap';
import { PlayFill, StopFill, Eye, EyeSlash, Clock, CheckCircle, XCircle, ExclamationTriangle } from 'react-bootstrap-icons';
import WorkflowExecutionApi, { 
  WorkflowExecutionRequest, 
  ExecutionStatus, 
  ExecutionLog 
} from '../../shared/workflowExecutionApi';

interface WorkflowExecutionProps {
  workflowId: number;
  workflowName: string;
  onExecutionComplete?: (executionId: string) => void;
}

const WorkflowExecution: React.FC<WorkflowExecutionProps> = ({ 
  workflowId, 
  workflowName, 
  onExecutionComplete 
}) => {
  const [executionRequest, setExecutionRequest] = useState<WorkflowExecutionRequest>({
    workflow_id: workflowId,
    input_data: {},
    verbose: false
  });
  
  const [isExecuting, setIsExecuting] = useState(false);
  const [currentExecution, setCurrentExecution] = useState<ExecutionStatus | null>(null);
  const [executionLogs, setExecutionLogs] = useState<ExecutionLog[]>([]);
  const [showLogs, setShowLogs] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pollingInterval, setPollingInterval] = useState<NodeJS.Timeout | null>(null);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollingInterval) {
        clearInterval(pollingInterval);
      }
    };
  }, [pollingInterval]);

  const handleInputDataChange = (key: string, value: any) => {
    setExecutionRequest(prev => ({
      ...prev,
      input_data: {
        ...prev.input_data,
        [key]: value
      }
    }));
  };

  const startExecution = async () => {
    try {
      setIsExecuting(true);
      setError(null);
      setExecutionLogs([]);
      
      // Start workflow execution
      const response = await WorkflowExecutionApi.executeWorkflow(executionRequest);
      
      if (response.status === 'success') {
        setCurrentExecution({
          execution_id: response.execution_id,
          workflow_id: workflowId,
          workflow_name: workflowName,
          user_id: 0, // Will be filled by backend
          username: '', // Will be filled by backend
          status: 'pending',
          start_time: new Date().toISOString(),
          verbose: executionRequest.verbose || false,
          progress: 0,
          results: {},
          errors: {}
        });
        
        // Start polling for status updates
        startPolling(response.execution_id);
        
        // Notify parent component
        if (onExecutionComplete) {
          onExecutionComplete(response.execution_id);
        }
      } else {
        setError('Failed to start workflow execution');
      }
    } catch (err) {
      setError(`Error starting execution: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsExecuting(false);
    }
  };

  const startPolling = (executionId: string) => {
    const interval = setInterval(async () => {
      try {
        const status = await WorkflowExecutionApi.getExecutionStatus(executionId);
        setCurrentExecution(status);
        
        // Get execution logs
        const logs = await WorkflowExecutionApi.getExecutionLogs(executionId);
        setExecutionLogs(logs.logs);
        
        // Stop polling if execution is complete
        if (['completed', 'failed', 'cancelled'].includes(status.status)) {
          clearInterval(interval);
          setPollingInterval(null);
          setIsExecuting(false);
        }
      } catch (err) {
        console.error('Error polling execution status:', err);
      }
    }, 2000);
    
    setPollingInterval(interval);
  };

  const cancelExecution = async () => {
    if (!currentExecution) return;
    
    try {
      await WorkflowExecutionApi.cancelExecution(currentExecution.execution_id);
      
      // Update local state
      setCurrentExecution(prev => prev ? { ...prev, status: 'cancelled' } : null);
      setIsExecuting(false);
      
      if (pollingInterval) {
        clearInterval(pollingInterval);
        setPollingInterval(null);
      }
    } catch (err) {
      setError(`Error cancelling execution: ${err instanceof Error ? err.message : 'Unknown error'}`);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'pending':
        return <Badge bg="secondary"><Clock className="me-1" />Pending</Badge>;
      case 'running':
        return <Badge bg="primary"><Spinner animation="border" size="sm" className="me-1" />Running</Badge>;
      case 'completed':
        return <Badge bg="success"><CheckCircle className="me-1" />Completed</Badge>;
      case 'failed':
        return <Badge bg="danger"><XCircle className="me-1" />Failed</Badge>;
      case 'cancelled':
        return <Badge bg="warning"><ExclamationTriangle className="me-1" />Cancelled</Badge>;
      default:
        return <Badge bg="secondary">{status}</Badge>;
    }
  };

  const getProgressColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'failed':
      case 'cancelled':
        return 'danger';
      case 'running':
        return 'primary';
      default:
        return 'secondary';
    }
  };

  return (
    <div className="workflow-execution">
      <Card className="mb-3">
        <Card.Header>
          <h5 className="mb-0">
            <PlayFill className="me-2" />
            Execute Workflow: {workflowName}
          </h5>
        </Card.Header>
        <Card.Body>
          <Form>
            <Form.Group className="mb-3">
              <Form.Label>Input Data (JSON)</Form.Label>
              <Form.Control
                as="textarea"
                rows={3}
                placeholder='{"input_path": "/path/to/file", "output_format": "mp4"}'
                value={JSON.stringify(executionRequest.input_data, null, 2)}
                onChange={(e) => {
                  try {
                    const parsed = JSON.parse(e.target.value);
                    setExecutionRequest(prev => ({ ...prev, input_data: parsed }));
                  } catch {
                    // Invalid JSON, ignore
                  }
                }}
              />
              <Form.Text className="text-muted">
                Enter JSON data to pass to the workflow (optional)
              </Form.Text>
            </Form.Group>
            
            <Form.Group className="mb-3">
              <Form.Check
                type="checkbox"
                label="Verbose Logging"
                checked={executionRequest.verbose}
                onChange={(e) => setExecutionRequest(prev => ({ ...prev, verbose: e.target.checked }))}
              />
            </Form.Group>
            
            <div className="d-flex gap-2">
              <Button
                variant="primary"
                onClick={startExecution}
                disabled={isExecuting}
                className="d-flex align-items-center"
              >
                {isExecuting ? (
                  <>
                    <Spinner animation="border" size="sm" className="me-2" />
                    Starting...
                  </>
                ) : (
                  <>
                    <PlayFill className="me-2" />
                    Execute Workflow
                  </>
                )}
              </Button>
              
              {currentExecution && ['pending', 'running'].includes(currentExecution.status) && (
                <Button
                  variant="danger"
                  onClick={cancelExecution}
                  className="d-flex align-items-center"
                >
                  <StopFill className="me-2" />
                  Cancel
                </Button>
              )}
            </div>
          </Form>
        </Card.Body>
      </Card>

      {/* Execution Status */}
      {currentExecution && (
        <Card className="mb-3">
          <Card.Header>
            <div className="d-flex justify-content-between align-items-center">
              <h6 className="mb-0">Execution Status</h6>
              {getStatusBadge(currentExecution.status)}
            </div>
          </Card.Header>
          <Card.Body>
            <div className="mb-3">
              <div className="d-flex justify-content-between mb-1">
                <small>Progress</small>
                <small>{currentExecution.progress}%</small>
              </div>
              <ProgressBar
                variant={getProgressColor(currentExecution.status)}
                now={currentExecution.progress}
                animated={currentExecution.status === 'running'}
              />
            </div>
            
            <div className="row">
              <div className="col-md-6">
                <small className="text-muted">Execution ID:</small>
                <div className="font-monospace">{currentExecution.execution_id}</div>
              </div>
              <div className="col-md-6">
                <small className="text-muted">Started:</small>
                <div>{new Date(currentExecution.start_time).toLocaleString()}</div>
              </div>
            </div>
            
            {currentExecution.end_time && (
              <div className="mt-2">
                <small className="text-muted">Completed:</small>
                <div>{new Date(currentExecution.end_time).toLocaleString()}</div>
              </div>
            )}
            
            {currentExecution.current_node && (
              <div className="mt-2">
                <small className="text-muted">Current Node:</small>
                <div>{currentExecution.current_node}</div>
              </div>
            )}
            
            {currentExecution.errors && Object.keys(currentExecution.errors).length > 0 && (
              <Alert variant="danger" className="mt-3">
                <h6>Errors:</h6>
                <pre className="mb-0">{JSON.stringify(currentExecution.errors, null, 2)}</pre>
              </Alert>
            )}
            
            {currentExecution.results && Object.keys(currentExecution.results).length > 0 && (
              <Alert variant="success" className="mt-3">
                <h6>Results:</h6>
                <pre className="mb-0">{JSON.stringify(currentExecution.results, null, 2)}</pre>
              </Alert>
            )}
          </Card.Body>
        </Card>
      )}

      {/* Execution Logs */}
      {executionLogs.length > 0 && (
        <Card>
          <Card.Header>
            <div className="d-flex justify-content-between align-items-center">
              <h6 className="mb-0">Execution Logs</h6>
              <Button
                variant="outline-secondary"
                size="sm"
                onClick={() => setShowLogs(!showLogs)}
              >
                {showLogs ? <EyeSlash className="me-1" /> : <Eye className="me-1" />}
                {showLogs ? 'Hide' : 'Show'} Logs
              </Button>
            </div>
          </Card.Header>
          {showLogs && (
            <Card.Body>
              <div className="execution-logs" style={{ maxHeight: '400px', overflowY: 'auto' }}>
                {executionLogs.map((log, index) => (
                  <div key={index} className={`log-entry mb-2 p-2 border-start border-${log.level === 'error' ? 'danger' : log.level === 'warning' ? 'warning' : 'info'}`}>
                    <div className="d-flex justify-content-between align-items-start">
                      <div className="flex-grow-1">
                        <Badge bg={log.level === 'error' ? 'danger' : log.level === 'warning' ? 'warning' : 'info'} className="me-2">
                          {log.level.toUpperCase()}
                        </Badge>
                        <span className="text-muted">
                          {new Date(log.timestamp).toLocaleTimeString()}
                        </span>
                        {log.service_type && (
                          <Badge bg="secondary" className="ms-2">
                            {log.service_type}
                          </Badge>
                        )}
                      </div>
                    </div>
                    <div className="mt-1">{log.message}</div>
                    {log.details && (
                      <details className="mt-2">
                        <summary>Details</summary>
                        <pre className="mt-2 mb-0 small">{JSON.stringify(log.details, null, 2)}</pre>
                      </details>
                    )}
                  </div>
                ))}
              </div>
            </Card.Body>
          )}
        </Card>
      )}

      {/* Error Display */}
      {error && (
        <Alert variant="danger" className="mt-3">
          <Alert.Heading>Execution Error</Alert.Heading>
          <p>{error}</p>
        </Alert>
      )}
    </div>
  );
};

export default WorkflowExecution;
