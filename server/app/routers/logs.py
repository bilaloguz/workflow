from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional, List
from datetime import datetime, timedelta
from pydantic import BaseModel
from ..deps import require_admin, get_current_user
from ..models import User, LogLevel
from ..logging_service import db_logger
from ..db import get_db
from sqlalchemy.orm import Session
from ..models import Log

router = APIRouter(prefix="/logs", tags=["logs"], dependencies=[Depends(require_admin)])


class LogResponse(BaseModel):
    """Response model for log entries"""
    id: int
    timestamp: str
    execution_id: Optional[str] = None
    workflow_id: Optional[int] = None
    node_id: Optional[int] = None
    service_type: Optional[str] = None
    level: str
    message: str
    details: dict = {}
    user_id: Optional[int] = None

    class Config:
        from_attributes = True


class LogFilterRequest(BaseModel):
    """Request model for filtering logs"""
    execution_id: Optional[str] = None
    workflow_id: Optional[int] = None
    node_id: Optional[int] = None
    service_type: Optional[str] = None
    level: Optional[str] = None
    user_id: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    limit: int = 1000
    offset: int = 0


class LogStatisticsResponse(BaseModel):
    """Response model for log statistics"""
    total_logs: int
    level_distribution: dict
    service_distribution: dict
    time_range: dict


@router.get("/", response_model=List[LogResponse])
def get_logs(
    execution_id: Optional[str] = Query(None, description="Filter by execution ID"),
    workflow_id: Optional[int] = Query(None, description="Filter by workflow ID"),
    node_id: Optional[int] = Query(None, description="Filter by node ID"),
    service_type: Optional[str] = Query(None, description="Filter by service type"),
    level: Optional[str] = Query(None, description="Filter by log level"),
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    start_time: Optional[str] = Query(None, description="Filter by start time (ISO format)"),
    end_time: Optional[str] = Query(None, description="Filter by end time (ISO format)"),
    hours: Optional[int] = Query(24, description="Get logs from last N hours"),
    limit: int = Query(1000, description="Maximum number of logs to return"),
    offset: int = Query(0, description="Number of logs to skip"),
    current_user: User = Depends(get_current_user)
):
    """Get logs with filtering options"""
    try:
        # Parse time filters
        start_dt = None
        end_dt = None
        
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid start_time format. Use ISO format.")
        
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid end_time format. Use ISO format.")
        
        # If no time filters specified, use hours parameter
        if not start_dt and not end_dt and hours:
            start_dt = datetime.utcnow() - timedelta(hours=hours)
        
        # Parse log level
        log_level = None
        if level:
            try:
                log_level = LogLevel(level.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid log level: {level}")
        
        # Get logs
        logs = db_logger.get_logs(
            execution_id=execution_id,
            workflow_id=workflow_id,
            node_id=node_id,
            service_type=service_type,
            level=log_level,
            user_id=user_id,
            start_time=start_dt,
            end_time=end_dt,
            limit=limit,
            offset=offset
        )
        
        return logs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve logs: {str(e)}")


@router.get("/execution/{execution_id}", response_model=List[LogResponse])
def get_execution_logs(
    execution_id: str,
    limit: int = Query(1000, description="Maximum number of logs to return"),
    current_user: User = Depends(get_current_user)
):
    """Get all logs for a specific execution"""
    try:
        logs = db_logger.get_execution_logs(execution_id, limit)
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve execution logs: {str(e)}")


@router.get("/workflow/{workflow_id}", response_model=List[LogResponse])
def get_workflow_logs(
    workflow_id: int,
    limit: int = Query(1000, description="Maximum number of logs to return"),
    current_user: User = Depends(get_current_user)
):
    """Get all logs for a specific workflow"""
    try:
        logs = db_logger.get_workflow_logs(workflow_id, limit)
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve workflow logs: {str(e)}")


@router.get("/recent", response_model=List[LogResponse])
def get_recent_logs(
    hours: int = Query(24, description="Number of hours to look back"),
    limit: int = Query(1000, description="Maximum number of logs to return"),
    current_user: User = Depends(get_current_user)
):
    """Get recent logs from the last N hours"""
    try:
        logs = db_logger.get_recent_logs(hours, limit)
        return logs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve recent logs: {str(e)}")


@router.get("/statistics", response_model=LogStatisticsResponse)
def get_log_statistics(
    workflow_id: Optional[int] = Query(None, description="Filter by workflow ID"),
    execution_id: Optional[str] = Query(None, description="Filter by execution ID"),
    hours: int = Query(24, description="Number of hours to analyze"),
    current_user: User = Depends(get_current_user)
):
    """Get log statistics and analytics"""
    try:
        stats = db_logger.get_log_statistics(
            workflow_id=workflow_id,
            execution_id=execution_id,
            hours=hours
        )
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve log statistics: {str(e)}")


@router.get("/levels")
def get_log_levels():
    """Get available log levels"""
    return {"levels": [level.value for level in LogLevel]}


@router.get("/service-types")
def get_service_types():
    """Get unique service types from logs"""
    try:
        db = next(get_db())
        service_types = db.query(Log.service_type).distinct().filter(
            Log.service_type.isnot(None)
        ).all()
        return {"service_types": [st.service_type for st in service_types]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve service types: {str(e)}")


@router.post("/filter", response_model=List[LogResponse])
def filter_logs(
    filter_request: LogFilterRequest,
    current_user: User = Depends(get_current_user)
):
    """Filter logs using a request body"""
    try:
        # Parse time filters
        start_dt = None
        end_dt = None
        
        if filter_request.start_time:
            try:
                start_dt = datetime.fromisoformat(filter_request.start_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid start_time format. Use ISO format.")
        
        if filter_request.end_time:
            try:
                end_dt = datetime.fromisoformat(filter_request.end_time.replace('Z', '+00:00'))
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid end_time format. Use ISO format.")
        
        # Parse log level
        log_level = None
        if filter_request.level:
            try:
                log_level = LogLevel(filter_request.level.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid log level: {filter_request.level}")
        
        # Get logs
        logs = db_logger.get_logs(
            execution_id=filter_request.execution_id,
            workflow_id=filter_request.workflow_id,
            node_id=filter_request.node_id,
            service_type=filter_request.service_type,
            level=log_level,
            user_id=filter_request.user_id,
            start_time=start_dt,
            end_time=end_dt,
            limit=filter_request.limit,
            offset=filter_request.offset
        )
        
        return logs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to filter logs: {str(e)}")


@router.delete("/cleanup")
def cleanup_old_logs(
    days: int = Query(30, description="Delete logs older than N days"),
    current_user: User = Depends(get_current_user)
):
    """Clean up old logs (admin only)"""
    try:
        if current_user.role != "admin":
            raise HTTPException(status_code=403, detail="Only admins can cleanup logs")
        
        deleted_count = db_logger.cleanup_old_logs(days)
        return {"message": f"Cleaned up {deleted_count} logs older than {days} days"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to cleanup logs: {str(e)}")


@router.get("/export")
def export_logs(
    format: str = Query("json", description="Export format (json, csv)"),
    execution_id: Optional[str] = Query(None, description="Filter by execution ID"),
    workflow_id: Optional[int] = Query(None, description="Filter by workflow ID"),
    hours: int = Query(24, description="Export logs from last N hours"),
    current_user: User = Depends(get_current_user)
):
    """Export logs in various formats"""
    try:
        # Get logs
        start_time = datetime.utcnow() - timedelta(hours=hours)
        logs = db_logger.get_logs(
            execution_id=execution_id,
            workflow_id=workflow_id,
            start_time=start_time,
            limit=10000  # Reasonable limit for export
        )
        
        if format.lower() == "json":
            return {
                "format": "json",
                "exported_at": datetime.utcnow().isoformat(),
                "total_logs": len(logs),
                "logs": [
                    {
                        "id": log.id,
                        "timestamp": log.timestamp.isoformat(),
                        "execution_id": log.execution_id,
                        "workflow_id": log.workflow_id,
                        "node_id": log.node_id,
                        "service_type": log.service_type,
                        "level": log.level,
                        "message": log.message,
                        "details": log.details,
                        "user_id": log.user_id
                    }
                    for log in logs
                ]
            }
        elif format.lower() == "csv":
            # Generate CSV content
            csv_lines = ["id,timestamp,execution_id,workflow_id,node_id,service_type,level,message,user_id"]
            for log in logs:
                csv_lines.append(
                    f"{log.id},{log.timestamp.isoformat()},{log.execution_id or ''},"
                    f"{log.workflow_id or ''},{log.node_id or ''},{log.service_type or ''},"
                    f"{log.level},{log.message.replace(',', ';')},{log.user_id or ''}"
                )
            
            return {
                "format": "csv",
                "exported_at": datetime.utcnow().isoformat(),
                "total_logs": len(logs),
                "content": "\n".join(csv_lines)
            }
        else:
            raise HTTPException(status_code=400, detail="Unsupported export format. Use 'json' or 'csv'")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export logs: {str(e)}")
