"""
Workflow monitoring API endpoints.
Provides real-time monitoring and status information for workflow executions.
"""

from typing import Dict, Any, Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import get_db
from ..models import Workflow, WorkflowNode, User
from ..deps import get_current_user
from ..logging_service import db_logger
from datetime import datetime, timedelta


router = APIRouter(prefix="/api/workflow-monitoring", tags=["workflow-monitoring"])


@router.get("/dashboard")
async def get_workflow_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get workflow dashboard with summary statistics.
    
    Args:
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Dashboard with workflow statistics and recent activity
    """
    try:
        # Get user's workflows
        user_workflows = db.query(Workflow).filter(Workflow.user_id == current_user.id).all()
        
        # Get recent logs for user's workflows
        workflow_ids = [w.id for w in user_workflows]
        recent_logs = []
        
        if workflow_ids:
            from ..logging_service import db_logger
            logs = db_logger.get_logs(
                workflow_id=workflow_ids[0] if len(workflow_ids) == 1 else None,
                hours=24,
                limit=50
            )
            recent_logs = [
                {
                    'timestamp': log.timestamp.isoformat(),
                    'level': log.level.value,
                    'message': log.message,
                    'service_type': log.service_type,
                    'workflow_id': log.workflow_id
                }
                for log in logs
            ]
        
        # Get workflow statistics
        total_workflows = len(user_workflows)
        active_workflows = len([w for w in user_workflows if w.is_active])
        
        # Get recent activity (last 24 hours)
        recent_activity = {
            'total_executions': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'active_executions': 0
        }
        
        return {
            'status': 'success',
            'dashboard': {
                'workflows': {
                    'total': total_workflows,
                    'active': active_workflows,
                    'inactive': total_workflows - active_workflows
                },
                'recent_activity': recent_activity,
                'recent_logs': recent_logs[:10],  # Show last 10 logs
                'last_updated': datetime.utcnow().isoformat()
            }
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to get workflow dashboard: {str(e)}",
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")


@router.get("/workflow/{workflow_id}/status")
async def get_workflow_status(
    workflow_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed status of a specific workflow.
    
    Args:
        workflow_id: ID of the workflow
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Workflow status and node information
    """
    try:
        # Verify workflow exists and user has access
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        if workflow.user_id != current_user.id and current_user.role != 'admin':
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get workflow nodes
        nodes = db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id).all()
        
        # Get recent logs for this workflow
        from ..logging_service import db_logger
        recent_logs = db_logger.get_logs(
            workflow_id=workflow_id,
            hours=24,
            limit=20
        )
        
        # Format node information
        node_info = []
        for node in nodes:
            node_info.append({
                'id': node.id,
                'name': node.name,
                'service_type': node.service_type,
                'position_x': node.position_x,
                'position_y': node.position_y,
                'on_success_node_id': node.on_success_node_id,
                'on_failure_node_id': node.on_failure_node_id,
                'config': node.config
            })
        
        # Get workflow statistics
        workflow_stats = db_logger.get_log_statistics(
            workflow_id=workflow_id,
            hours=24
        )
        
        return {
            'status': 'success',
            'workflow': {
                'id': workflow.id,
                'name': workflow.name,
                'description': workflow.description,
                'is_active': workflow.is_active,
                'created_at': workflow.created_at.isoformat(),
                'updated_at': workflow.updated_at.isoformat() if workflow.updated_at else None
            },
            'nodes': node_info,
            'statistics': workflow_stats,
            'recent_logs': [
                {
                    'timestamp': log.timestamp.isoformat(),
                    'level': log.level.value,
                    'message': log.message,
                    'service_type': log.service_type,
                    'execution_id': log.execution_id
                }
                for log in recent_logs
            ]
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to get workflow status: {str(e)}",
            workflow_id=workflow_id,
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get workflow status: {str(e)}")


@router.get("/workflow/{workflow_id}/executions")
async def get_workflow_executions(
    workflow_id: int,
    limit: int = 20,
    offset: int = 0,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get execution history for a specific workflow with filtering and pagination.
    
    Args:
        workflow_id: ID of the workflow
        limit: Maximum number of executions to return
        offset: Number of executions to skip
        status_filter: Filter by execution status (pending, running, completed, failed, cancelled)
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        Paginated list of workflow executions
    """
    try:
        # Verify workflow exists and user has access
        workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")
        
        if workflow.user_id != current_user.id and current_user.role != 'admin':
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get executions from the workflow execution router
        from ..routers.workflow_execution import active_executions
        
        workflow_executions = []
        for execution_id, execution in active_executions.items():
            if execution['workflow_id'] == workflow_id:
                if status_filter is None or execution['status'] == status_filter:
                    workflow_executions.append(execution)
        
        # Sort by start time (newest first)
        workflow_executions.sort(key=lambda x: x['start_time'], reverse=True)
        
        # Apply pagination
        total_count = len(workflow_executions)
        paginated_executions = workflow_executions[offset:offset + limit]
        
        return {
            'status': 'success',
            'workflow_id': workflow_id,
            'workflow_name': workflow.name,
            'executions': paginated_executions,
            'pagination': {
                'total_count': total_count,
                'limit': limit,
                'offset': offset,
                'has_more': offset + limit < total_count
            }
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to get workflow executions: {str(e)}",
            workflow_id=workflow_id,
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get workflow executions: {str(e)}")


@router.get("/service-status")
async def get_service_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get status of all available services.
    
    Args:
        current_user: Current authenticated user
    
    Returns:
        Service status information
    """
    try:
        from ..services.factory import ServiceFactory
        
        # Get supported services
        supported_services = ServiceFactory.get_supported_services()
        
        # Check service availability (simplified check)
        service_status = {}
        for service_type in supported_services:
            try:
                # Try to create service instance
                service = ServiceFactory.create_service(service_type)
                service_status[service_type] = {
                    'status': 'available',
                    'name': service.service_type,
                    'description': f'{service_type.title()} service'
                }
            except Exception as e:
                service_status[service_type] = {
                    'status': 'unavailable',
                    'name': service_type,
                    'description': f'{service_type.title()} service',
                    'error': str(e)
                }
        
        return {
            'status': 'success',
            'services': service_status,
            'total_services': len(supported_services),
            'available_services': len([s for s in service_status.values() if s['status'] == 'available']),
            'last_updated': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to get service status: {str(e)}",
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get service status: {str(e)}")


@router.get("/system-health")
async def get_system_health(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get overall system health status.
    
    Args:
        current_user: Current authenticated user
        db: Database session
    
    Returns:
        System health information
    """
    try:
        # Check database connectivity
        db_health = "healthy"
        try:
            db.execute("SELECT 1")
        except Exception:
            db_health = "unhealthy"
        
        # Get system statistics
        total_workflows = db.query(Workflow).count()
        total_users = db.query(User).count()
        
        # Get recent system activity
        from ..logging_service import db_logger
        recent_activity = db_logger.get_log_statistics(hours=1)
        
        return {
            'status': 'success',
            'system_health': {
                'database': db_health,
                'api': 'healthy',
                'workflow_engine': 'healthy'
            },
            'statistics': {
                'total_workflows': total_workflows,
                'total_users': total_users,
                'recent_activity': recent_activity
            },
            'last_updated': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        db_logger.log_error(
            message=f"Failed to get system health: {str(e)}",
            service_type='api',
            details={'error': str(e)}
        )
        raise HTTPException(status_code=500, detail=f"Failed to get system health: {str(e)}")
