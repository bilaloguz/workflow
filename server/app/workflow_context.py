"""
WorkflowContext - Manages shared data and communication between services during workflow execution.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import json
from dataclasses import dataclass, asdict


@dataclass
class ServiceOutput:
    """Structured output from a service execution"""
    service_type: str
    node_id: int
    timestamp: datetime
    status: str  # 'success', 'failure', 'skipped'
    data: Dict[str, Any]
    error_message: Optional[str] = None
    execution_time: Optional[float] = None


class WorkflowContext:
    """
    Context object that flows through the workflow, allowing services to share data
    and communicate with each other.
    """
    
    def __init__(self, execution_id: str, workflow_id: int):
        self.execution_id = execution_id
        self.workflow_id = workflow_id
        self.created_at = datetime.utcnow()
        
        # Shared data storage - services can read/write here
        self.data: Dict[str, Any] = {}
        
        # Service outputs - structured results from each service
        self.service_outputs: Dict[int, ServiceOutput] = {}  # node_id -> ServiceOutput
        
        # File paths discovered and processed
        self.file_paths: Dict[str, str] = {}  # service_type -> file_path
        
        # Execution metadata
        self.metadata: Dict[str, Any] = {
            'start_time': self.created_at,
            'trigger_type': None,
            'input_data': {}
        }
        
        # Event log for debugging and monitoring
        self.events: List[Dict[str, Any]] = []
    
    def set_data(self, key: str, value: Any) -> None:
        """Set a value in the shared data context"""
        self.data[key] = value
        self._log_event('data_set', {'key': key, 'value_type': type(value).__name__})
    
    def get_data(self, key: str, default: Any = None) -> Any:
        """Get a value from the shared data context"""
        return self.data.get(key, default)
    
    def has_data(self, key: str) -> bool:
        """Check if a key exists in the shared data context"""
        return key in self.data
    
    def set_service_output(self, node_id: int, service_type: str, status: str, 
                          data: Dict[str, Any], error_message: Optional[str] = None,
                          execution_time: Optional[float] = None) -> None:
        """Store the output from a service execution"""
        output = ServiceOutput(
            service_type=service_type,
            node_id=node_id,
            timestamp=datetime.utcnow(),
            status=status,
            data=data,
            error_message=error_message,
            execution_time=execution_time
        )
        self.service_outputs[node_id] = output
        self._log_event('service_output', {
            'node_id': node_id,
            'service_type': service_type,
            'status': status
        })
    
    def get_service_output(self, node_id: int) -> Optional[ServiceOutput]:
        """Get the output from a specific service node"""
        return self.service_outputs.get(node_id)
    
    def get_latest_output_by_type(self, service_type: str) -> Optional[ServiceOutput]:
        """Get the most recent output from a specific service type"""
        outputs = [o for o in self.service_outputs.values() if o.service_type == service_type]
        if not outputs:
            return None
        return max(outputs, key=lambda x: x.timestamp)
    
    def set_file_path(self, service_type: str, file_path: str) -> None:
        """Set a file path for a specific service type"""
        self.file_paths[service_type] = file_path
        self._log_event('file_path_set', {'service_type': service_type, 'file_path': file_path})
    
    def get_file_path(self, service_type: str) -> Optional[str]:
        """Get a file path for a specific service type"""
        return self.file_paths.get(service_type)
    
    def get_input_file_path(self) -> Optional[str]:
        """Get the input file path (usually from watcher)"""
        return self.get_file_path('watcher')
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Set metadata about the workflow execution"""
        self.metadata[key] = value
    
    def get_metadata(self, key: str, default: Any = None) -> Any:
        """Get metadata about the workflow execution"""
        return self.metadata.get(key, default)
    
    def _log_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Log an event for debugging and monitoring"""
        event = {
            'timestamp': datetime.utcnow().isoformat(),
            'type': event_type,
            'data': data
        }
        self.events.append(event)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the workflow context for logging/debugging"""
        return {
            'execution_id': self.execution_id,
            'workflow_id': self.workflow_id,
            'created_at': self.created_at.isoformat(),
            'data_keys': list(self.data.keys()),
            'service_outputs_count': len(self.service_outputs),
            'file_paths': self.file_paths,
            'events_count': len(self.events),
            'metadata': self.metadata
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary for serialization"""
        return {
            'execution_id': self.execution_id,
            'workflow_id': self.workflow_id,
            'created_at': self.created_at.isoformat(),
            'data': self.data,
            'service_outputs': {str(k): asdict(v) for k, v in self.service_outputs.items()},
            'file_paths': self.file_paths,
            'metadata': self.metadata,
            'events': self.events
        }
