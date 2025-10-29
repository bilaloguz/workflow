from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import Dict, Any, Optional
from pydantic import BaseModel
from ..deps import require_admin
from ..workflow_engine import (
    execute_workflow, 
    get_workflow_status, 
    cancel_workflow, 
    get_all_workflow_executions,
    ExecutionStatus,
    NodeExecutionStatus
)
from ..crud_workflows import get_workflow, get_workflow_nodes
from ..db import get_db
from sqlalchemy.orm import Session

router = APIRouter(prefix="/executions", tags=["executions"], dependencies=[Depends(require_admin)])


class WorkflowExecutionRequest(BaseModel):
    """Request model for starting a workflow execution"""
    workflow_id: int
    input_data: Dict[str, Any] = {}
    execution_id: Optional[str] = None
    verbose: bool = False


class WorkflowExecutionResponse(BaseModel):
    """Response model for workflow execution"""
    execution_id: str
    workflow_id: int
    status: str
    message: str


class ExecutionStatusResponse(BaseModel):
    """Response model for execution status"""
    execution_id: str
    workflow_id: int
    status: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration: Optional[str] = None
    current_node: Optional[int] = None
    execution_path: list[int] = []
    results: Dict[str, Any] = {}
    errors: Dict[str, str] = {}
    global_context: Dict[str, Any] = {}


@router.post("/start", response_model=WorkflowExecutionResponse)
async def start_workflow_execution(
    request: WorkflowExecutionRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Start a new workflow execution"""
    try:
        # Validate workflow exists
        workflow = get_workflow(db, request.workflow_id)
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Validate workflow has nodes
        nodes = get_workflow_nodes(db, request.workflow_id)
        if not nodes:
            raise HTTPException(status_code=400, detail="Workflow has no nodes")
        
        # Start execution
        execution_id = await execute_workflow(
            workflow_id=request.workflow_id,
            input_data=request.input_data,
            execution_id=request.execution_id,
            verbose=request.verbose
        )
        
        return WorkflowExecutionResponse(
            execution_id=execution_id,
            workflow_id=request.workflow_id,
            status="started",
            message=f"Workflow execution started with ID: {execution_id}"
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start workflow execution: {str(e)}")


@router.get("/status/{execution_id}", response_model=ExecutionStatusResponse)
def get_execution_status(execution_id: str):
    """Get the status of a workflow execution"""
    execution = get_workflow_status(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    # Convert execution to response format
    duration = execution.get_duration()
    duration_str = str(duration) if duration else None
    
    return ExecutionStatusResponse(
        execution_id=execution.execution_id,
        workflow_id=execution.workflow_id,
        status=execution.status.value,
        start_time=execution.start_time.isoformat() if execution.start_time else None,
        end_time=execution.end_time.isoformat() if execution.end_time else None,
        duration=duration_str,
        current_node=execution.current_node,
        execution_path=execution.execution_path,
        results=execution.results,
        errors=execution.errors,
        global_context=execution.global_context
    )


@router.post("/cancel/{execution_id}")
def cancel_execution(execution_id: str):
    """Cancel a workflow execution"""
    success = cancel_workflow(execution_id)
    if not success:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    return {"message": f"Execution {execution_id} cancelled successfully"}


@router.get("/active")
def get_active_executions():
    """Get all active workflow executions"""
    executions = get_all_workflow_executions()
    
    execution_list = []
    for execution in executions:
        duration = execution.get_duration()
        duration_str = str(duration) if duration else None
        
        execution_list.append({
            "execution_id": execution.execution_id,
            "workflow_id": execution.workflow_id,
            "status": execution.status.value,
            "start_time": execution.start_time.isoformat() if execution.start_time else None,
            "end_time": execution.end_time.isoformat() if execution.end_time else None,
            "duration": duration_str,
            "current_node": execution.current_node,
            "execution_path": execution.execution_path,
            "error_count": len(execution.errors)
        })
    
    return {"executions": execution_list}


@router.get("/services")
def get_supported_services():
    """Get list of supported service types"""
    from ..services import ServiceFactory
    
    services = ServiceFactory.get_supported_services()
    return {"services": [service.value for service in services]}


@router.get("/templates")
def get_workflow_templates():
    """Get predefined workflow templates"""
    from ..workflow_builder import get_workflow_templates
    
    templates = get_workflow_templates()
    return {"templates": templates}


@router.get("/services/{service_type}/config")
def get_service_config_schema(service_type: str):
    """Get configuration schema for a specific service type"""
    from ..services import ServiceFactory, ServiceType
    
    try:
        service_enum = ServiceType(service_type)
        service_class = ServiceFactory._services[service_enum]
        
        # Get validation requirements from service class
        config_schema = {
            "service_type": service_type,
            "description": service_class.__doc__ or f"Configuration for {service_type} service",
            "required_fields": [],
            "optional_fields": [],
            "example_config": {}
        }
        
        # Try to get required fields from validation method
        if hasattr(service_class, 'validate_config'):
            # Create a dummy instance to check validation
            dummy_config = {}
            service_instance = service_class(dummy_config)
            
            # This is a simplified approach - in a real implementation,
            # you might want to use Pydantic for proper schema generation
            if service_type == "thumbnail":
                config_schema["required_fields"] = ["output_path", "time_offset", "width", "height"]
                config_schema["example_config"] = {
                    "output_path": "/path/to/output/thumbnail.jpg",
                    "time_offset": "00:00:10",
                    "width": 320,
                    "height": 240
                }
            elif service_type == "transfer":
                config_schema["required_fields"] = ["destination_path"]
                config_schema["example_config"] = {
                    "destination_path": "/path/to/destination/file.mp4"
                }
            elif service_type == "low_res":
                config_schema["required_fields"] = ["output_path", "width", "height", "bitrate"]
                config_schema["example_config"] = {
                    "output_path": "/path/to/output/lowres.mp4",
                    "width": 640,
                    "height": 480,
                    "bitrate": "500k"
                }
            elif service_type == "ftp":
                config_schema["required_fields"] = ["host", "username", "password", "remote_path"]
                config_schema["optional_fields"] = ["port"]
                config_schema["example_config"] = {
                    "host": "ftp.example.com",
                    "username": "user",
                    "password": "password",
                    "remote_path": "/uploads/file.mp4",
                    "port": 21
                }
            elif service_type == "converter":
                config_schema["required_fields"] = ["output_path", "output_format"]
                config_schema["example_config"] = {
                    "output_path": "/path/to/output/converted.mp4",
                    "output_format": "mp4"
                }
            elif service_type == "watcher":
                config_schema["required_fields"] = ["watch_path", "file_patterns"]
                config_schema["example_config"] = {
                    "watch_path": "/path/to/watch",
                    "file_patterns": ["*.mp4", "*.avi"]
                }
            elif service_type == "database":
                config_schema["required_fields"] = ["db_path", "operation"]
                config_schema["example_config"] = {
                    "db_path": "/path/to/database.db",
                    "operation": "query",
                    "query": "SELECT * FROM files"
                }
            elif service_type == "mediainfo":
                config_schema["required_fields"] = []
                config_schema["optional_fields"] = ["output_format", "verbose", "include_technical", "include_tags", "include_cover_art"]
                config_schema["example_config"] = {
                    "output_format": "json",
                    "verbose": False,
                    "include_technical": True,
                    "include_tags": True,
                    "include_cover_art": True
                }
        
        return config_schema
        
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown service type: {service_type}")


@router.post("/test-service")
def test_service_config(
    service_type: str,
    config: Dict[str, Any],
    test_input: Dict[str, Any] = None
):
    """Test a service configuration with sample input"""
    from ..services import ServiceFactory, ServiceType, ServiceExecutionError
    
    try:
        service_enum = ServiceType(service_type)
        service = ServiceFactory.create_service(service_enum, config)
        
        # Validate configuration
        if not service.validate_config():
            raise HTTPException(status_code=400, detail="Invalid service configuration")
        
        # If test input provided, try to execute (with safety checks)
        if test_input:
            # Add safety checks for test execution
            if 'input_file' in test_input:
                input_file = test_input['input_file']
                if not input_file.startswith('/tmp/') and not input_file.startswith('./test/'):
                    raise HTTPException(
                        status_code=400, 
                        detail="Test input files must be in /tmp/ or ./test/ directories for safety"
                    )
            
            try:
                result = service.execute(test_input)
                return {
                    "status": "success",
                    "message": "Service configuration is valid and test execution successful",
                    "result": result
                }
            except ServiceExecutionError as e:
                return {
                    "status": "warning",
                    "message": "Service configuration is valid but test execution failed",
                    "error": str(e)
                }
        
        return {
            "status": "success",
            "message": "Service configuration is valid"
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown service type: {service_type}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Service test failed: {str(e)}")
