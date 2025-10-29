"""
Workflow execution API endpoints.
Provides endpoints for executing workflows and monitoring their progress.
"""

from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Workflow, WorkflowNode, User
from ..deps import get_current_user
from ..workflow_engine import execute_workflow
from ..workflow_context import WorkflowContext
from ..logging_service import db_logger
import asyncio
import uuid
from datetime import datetime


router = APIRouter(prefix="/api/workflow-execution", tags=["workflow-execution"])


# Store active executions (in production, use Redis or database)
active_executions: Dict[str, Dict[str, Any]] = {}


@router.post("/execute")
async def execute_workflow_endpoint(
    workflow_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    input_data: Optional[Dict[str, Any]] = None,
    verbose: bool = False
):
    """
    Execute a workflow asynchronously.
    
    Args:
        workflow_id: ID of the workflow to execute
        input_data: Optional input data for the workflow
        verbose: Whether to enable verbose logging
        background_tasks: FastAPI background tasks
        db: Database session
        current_user: Current authenticated user
    
    Returns:
        Execution details including execution ID
    """
    try:
        # Verify workflow exists and user has access
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        # Check if user has permission to execute this workflow
        # (You can add role-based access control here)
        
        # Generate execution ID
        execution_id = str(uuid.uuid4())
        
        # Create execution record
        execution_record = {
            'execution_id': execution_id,
            'workflow_id': workflow_id,
            'workflow_name': workflow.name,
            'user_id': current_user.id,
            'username': current_user.username,
            'status': 'pending',
            'start_time': datetime.utcnow(),
            'input_data': input_data,
            'verbose': verbose,
            'progress': 0,
            'current_node': None,
            'results': {},
            'errors': {}
        }
        
        # Store execution record
        active_executions[execution_id] = execution_record
        
        # Log execution start
        db_logger.log_info(
            message=f"Workflow execution requested: {workflow.name}",
            execution_id=execution_id,
            workflow_id=workflow_id,
            service_type='api',
            details={
                'user_id': current_user.id,
                'username': current_user.username,
                'input_data': input_data,
                'verbose': verbose
            }
        )
        
        # Start execution in background
        background_tasks.add_task(
            execute_workflow_background,
            execution_id,
            workflow_id,
            input_data,
            verbose,
            db
        )
        
        return {
            'status': 'success',
            'message': f'Workflow execution started: {workflow.name}',
            'execution_id': execution_id,
            'workflow_name': workflow.name,
            'status': 'pending'
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to start workflow execution: {str(e)}",
            workflow_id=workflow_id,
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to start workflow execution: {str(e)}")


async def execute_workflow_background(
    execution_id: str,
    workflow_id: int,
    input_data: Optional[Dict[str, Any]],
    verbose: bool,
    db: Session
):
    """Background task to execute workflow"""
    try:
        # Update execution status
        if execution_id in active_executions:
            active_executions[execution_id]['status'] = 'running'
            active_executions[execution_id]['start_time'] = datetime.utcnow()
        
        # Execute the workflow
        result = await execute_workflow(
            workflow_id=workflow_id,
            input_data=input_data,
            verbose=verbose,
            db=db
        )
        
        # Update execution record with results
        if execution_id in active_executions:
            active_executions[execution_id].update({
                'status': 'completed',
                'end_time': datetime.utcnow(),
                'results': result,
                'progress': 100,
                'current_node': None
            })
        
        # Log successful completion
        db_logger.log_info(
            message=f"Workflow execution completed successfully",
            execution_id=execution_id,
            workflow_id=workflow_id,
            service_type='api',
            details={'result': result}
        )
        
    except Exception as e:
        # Update execution record with error
        if execution_id in active_executions:
            active_executions[execution_id].update({
                'status': 'failed',
                'end_time': datetime.utcnow(),
                'errors': {'execution_error': str(e)},
                'progress': 0
            })
        
        # Log error
        db_logger.log_error(
            message=f"Workflow execution failed: {str(e)}",
            execution_id=execution_id,
            workflow_id=workflow_id,
            service_type='api',
            details={'error': str(e)}
        )


@router.get("/status/{execution_id}")
async def get_execution_status(
    execution_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get the status of a workflow execution.
    
    Args:
        execution_id: ID of the execution to check
        current_user: Current authenticated user
    
    Returns:
        Execution status and details
    """
    if execution_id not in active_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    execution = active_executions[execution_id]
    
    # Check if user has access to this execution
    if execution['user_id'] != current_user.id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Access denied")
    
    return execution


@router.get("/active")
async def get_active_executions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all active executions for the current user.
    
    Args:
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        List of active executions
    """
    user_executions = []
    
    for execution_id, execution in active_executions.items():
        if execution['user_id'] == current_user.id or current_user.role == 'admin':
            user_executions.append(execution)
    
    return {
        'executions': user_executions,
        'total_count': len(user_executions)
    }


@router.delete("/cancel/{execution_id}")
async def cancel_execution(
    execution_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Cancel a workflow execution.
    
    Args:
        execution_id: ID of the execution to cancel
        current_user: Current authenticated user
    
    Returns:
        Cancellation status
    """
    if execution_id not in active_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    execution = active_executions[execution_id]
    
    # Check if user has access to this execution
    if execution['user_id'] != current_user.id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Check if execution can be cancelled
    if execution['status'] in ['completed', 'failed', 'cancelled']:
        raise HTTPException(status_code=400, detail="Execution cannot be cancelled")
    
    # Update execution status
    execution['status'] = 'cancelled'
    execution['end_time'] = datetime.utcnow()
    
    # Log cancellation
    db_logger.log_info(
        message=f"Workflow execution cancelled by user",
        execution_id=execution_id,
        workflow_id=execution['workflow_id'],
        service_type='api',
        details={'cancelled_by': current_user.username}
    )
    
    return {
        'status': 'success',
        'message': 'Execution cancelled successfully',
        'execution_id': execution_id
    }


@router.get("/logs/{execution_id}")
async def get_execution_logs(
    execution_id: str,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get logs for a specific execution.
    
    Args:
        execution_id: ID of the execution
        limit: Maximum number of log entries to return
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        List of log entries
    """
    if execution_id not in active_executions:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    execution = active_executions[execution_id]
    
    # Check if user has access to this execution
    if execution['user_id'] != current_user.id and current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Get logs from database
    from ..logging_service import db_logger
    logs = db_logger.get_logs(
        execution_id=execution_id,
        limit=limit
    )
    
    return {
        'execution_id': execution_id,
        'logs': [
            {
                'timestamp': log.timestamp.isoformat(),
                'level': log.level.value,
                'message': log.message,
                'service_type': log.service_type,
                'details': log.details
            }
            for log in logs
        ],
        'total_count': len(logs)
    }


@router.get("/workflow/{workflow_id}/history")
async def get_workflow_execution_history(
    workflow_id: int,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get execution history for a specific workflow.
    
    Args:
        workflow_id: ID of the workflow
        limit: Maximum number of executions to return
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        List of previous executions
    """
    # Verify workflow exists
    workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Get executions for this workflow
    workflow_executions = []
    for execution_id, execution in active_executions.items():
        if execution['workflow_id'] == workflow_id:
            if execution['user_id'] == current_user.id or current_user.role == 'admin':
                workflow_executions.append(execution)
    
    # Sort by start time (newest first)
    workflow_executions.sort(key=lambda x: x['start_time'], reverse=True)
    
    return {
        'workflow_id': workflow_id,
        'workflow_name': workflow.name,
        'executions': workflow_executions[:limit],
        'total_count': len(workflow_executions)
    }
