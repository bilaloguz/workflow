import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from .models import Log, LogLevel
from .db import get_db


def _serialize_for_db(obj: Any) -> Any:
    """Serialize objects for database storage, handling datetime objects"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: _serialize_for_db(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_serialize_for_db(item) for item in obj]
    else:
        return obj


class DatabaseLogger:
    """Service for logging workflow execution events to database"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def log(
        self,
        level: LogLevel,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log a message to the database"""
        try:
            db = next(get_db())
            
            # Serialize details for database storage
            serialized_details = _serialize_for_db(details) if details else {}
            
            log_entry = Log(
                timestamp=datetime.utcnow(),
                execution_id=execution_id,
                workflow_id=workflow_id,
                node_id=node_id,
                service_type=service_type,
                level=level,
                message=message,
                details=serialized_details,
                user_id=user_id
            )
            
            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)
            
            # Also log to console for immediate feedback
            console_message = f"[{level.upper()}] {message}"
            if execution_id:
                console_message = f"[{execution_id}] {console_message}"
            
            if level == LogLevel.ERROR:
                self.logger.error(console_message)
            elif level == LogLevel.WARNING:
                self.logger.warning(console_message)
            elif level == LogLevel.INFO:
                self.logger.info(console_message)
            else:
                self.logger.debug(console_message)
            
            return log_entry
            
        except Exception as e:
            # Fallback to console logging if database fails
            self.logger.error(f"Failed to log to database: {e}")
            self.logger.error(f"Original message: [{level.upper()}] {message}")
            return None
    
    def log_info(
        self,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log an info message"""
        return self.log(
            LogLevel.INFO, message, execution_id, workflow_id, 
            node_id, service_type, details, user_id
        )
    
    def log_debug(
        self,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log a debug message"""
        return self.log(
            LogLevel.DEBUG, message, execution_id, workflow_id, 
            node_id, service_type, details, user_id
        )
    
    def log_warning(
        self,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log a warning message"""
        return self.log(
            LogLevel.WARNING, message, execution_id, workflow_id, 
            node_id, service_type, details, user_id
        )
    
    def log_error(
        self,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log an error message"""
        return self.log(
            LogLevel.ERROR, message, execution_id, workflow_id, 
            node_id, service_type, details, user_id
        )
    
    def log_critical(
        self,
        message: str,
        execution_id: Optional[str] = None,
        workflow_id: Optional[int] = None,
        node_id: Optional[int] = None,
        service_type: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[int] = None
    ) -> Log:
        """Log a critical message"""
        return self.log(
            LogLevel.CRITICAL, message, execution_id, workflow_id, 
            node_id, service_type, details, user_id
        )
    
    def get_logs(
        self,
        workflow_id: Optional[int] = None,
        execution_id: Optional[str] = None,
        service_type: Optional[str] = None,
        level: Optional[LogLevel] = None,
        hours: int = 24,
        limit: int = 100
    ) -> List[Log]:
        """Get logs with filtering options"""
        try:
            db = next(get_db())
            start_time = datetime.utcnow() - timedelta(hours=hours)
            
            query = db.query(Log).filter(Log.timestamp >= start_time)
            
            if workflow_id:
                query = query.filter(Log.workflow_id == workflow_id)
            if execution_id:
                query = query.filter(Log.execution_id == execution_id)
            if service_type:
                query = query.filter(Log.service_type == service_type)
            if level:
                query = query.filter(Log.level == level)
            
            return query.order_by(Log.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            self.logger.error(f"Failed to get logs: {e}")
            return []
    
    def get_log_statistics(
        self,
        workflow_id: Optional[int] = None,
        execution_id: Optional[str] = None,
        hours: int = 24
    ) -> Dict[str, Any]:
        """Get log statistics for analysis"""
        try:
            db = next(get_db())
            start_time = datetime.utcnow() - timedelta(hours=hours)
            
            query = db.query(Log).filter(Log.timestamp >= start_time)
            
            if workflow_id:
                query = query.filter(Log.workflow_id == workflow_id)
            if execution_id:
                query = query.filter(Log.execution_id == execution_id)
            
            # Count by level
            level_counts = {}
            for level in LogLevel:
                count = query.filter(Log.level == level).count()
                level_counts[level.value] = count
            
            # Count by service type
            service_counts = db.query(
                Log.service_type,
                db.func.count(Log.id).label('count')
            ).filter(
                Log.timestamp >= start_time
            ).group_by(Log.service_type).all()
            
            # Total count
            total_count = query.count()
            
            return {
                'total_logs': total_count,
                'level_distribution': level_counts,
                'service_distribution': {s.service_type: s.count for s in service_counts if s.service_type},
                'time_range': {
                    'start': start_time.isoformat(),
                    'end': datetime.utcnow().isoformat(),
                    'hours': hours
                }
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get log statistics: {e}")
            return {}
    
    def cleanup_old_logs(self, days: int = 30) -> int:
        """Clean up logs older than specified days"""
        try:
            db = next(get_db())
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Count logs to be deleted
            count = db.query(Log).filter(Log.timestamp < cutoff_date).count()
            
            # Delete old logs
            db.query(Log).filter(Log.timestamp < cutoff_date).delete()
            db.commit()
            
            self.logger.info(f"Cleaned up {count} logs older than {days} days")
            return count
            
        except Exception as e:
            self.logger.error(f"Failed to cleanup old logs: {e}")
            return 0


# Global logger instance
db_logger = DatabaseLogger()


# Convenience functions
def log_info(message: str, **kwargs) -> Log:
    """Log an info message to database"""
    return db_logger.log_info(message, **kwargs)


def log_debug(message: str, **kwargs) -> Log:
    """Log a debug message to database"""
    return db_logger.log_debug(message, **kwargs)


def log_warning(message: str, **kwargs) -> Log:
    """Log a warning message to database"""
    return db_logger.log_warning(message, **kwargs)


def log_error(message: str, **kwargs) -> Log:
    """Log an error message to database"""
    return db_logger.log_error(message, **kwargs)


def log_critical(message: str, **kwargs) -> Log:
    """Log a critical message to database"""
    return db_logger.log_critical(message, **kwargs)
