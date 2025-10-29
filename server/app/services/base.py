"""
Base service class that all services inherit from.
Provides common functionality and integration with WorkflowContext.
"""

import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from ..workflow_context import WorkflowContext
from ..logging_service import db_logger


class ServiceExecutionError(Exception):
    """Exception raised when a service execution fails"""
    pass


class BaseService(ABC):
    """Base class for all workflow services"""
    
    def __init__(self, service_type: str):
        self.service_type = service_type
    
    @abstractmethod
    def execute(self, context: WorkflowContext, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the service logic.
        
        Args:
            context: WorkflowContext object for sharing data between services
            config: Service-specific configuration
            
        Returns:
            Dict containing execution results
        """
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate the service configuration.
        
        Args:
            config: Service-specific configuration
            
        Returns:
            True if config is valid, False otherwise
        """
        pass
    
    def log_info(self, context: WorkflowContext, message: str, **kwargs) -> None:
        """Log an info message with context"""
        db_logger.log_info(
            message=message,
            execution_id=context.execution_id,
            workflow_id=context.workflow_id,
            service_type=self.service_type,
            **kwargs
        )
    
    def log_debug(self, context: WorkflowContext, message: str, **kwargs) -> None:
        """Log a debug message with context"""
        db_logger.log_debug(
            message=message,
            execution_id=context.execution_id,
            workflow_id=context.workflow_id,
            service_type=self.service_type,
            **kwargs
        )
    
    def log_warning(self, context: WorkflowContext, message: str, **kwargs) -> None:
        """Log a warning message with context"""
        db_logger.log_warning(
            message=message,
            execution_id=context.execution_id,
            workflow_id=context.workflow_id,
            service_type=self.service_type,
            **kwargs
        )
    
    def log_error(self, context: WorkflowContext, message: str, **kwargs) -> None:
        """Log an error message with context"""
        db_logger.log_error(
            message=message,
            execution_id=context.execution_id,
            workflow_id=context.workflow_id,
            service_type=self.service_type,
            **kwargs
        )
    
    def log_execution_start(self, context: WorkflowContext, config: Dict[str, Any]) -> None:
        """Log the start of service execution"""
        self.log_info(context, f"Starting {self.service_type} service execution", 
                     details={'config': config, 'context_summary': context.get_summary()})
    
    def log_execution_success(self, context: WorkflowContext, result: Dict[str, Any], 
                             execution_time: float) -> None:
        """Log successful service execution"""
        self.log_info(context, f"{self.service_type} service completed successfully",
                     details={'result': result, 'execution_time': execution_time})
    
    def log_execution_failure(self, context: WorkflowContext, error: Exception, 
                             execution_time: float) -> None:
        """Log failed service execution"""
        self.log_error(context, f"{self.service_type} service failed",
                      details={'error': str(error), 'execution_time': execution_time})
    
    def get_input_from_context(self, context: WorkflowContext, input_key: str, 
                              default: Any = None) -> Any:
        """
        Get input data from the workflow context.
        This is the primary method for services to receive data from upstream services.
        """
        # First try to get from service outputs
        for output in context.service_outputs.values():
            if input_key in output.data:
                return output.data[input_key]
        
        # Then try to get from shared data
        return context.get_data(input_key, default)
    
    def set_output_to_context(self, context: WorkflowContext, output_key: str, 
                             value: Any) -> None:
        """
        Set output data in the workflow context.
        This is the primary method for services to send data to downstream services.
        """
        context.set_data(output_key, value)
    
    def get_file_path_from_context(self, context: WorkflowContext, 
                                  service_type: str = 'watcher') -> Optional[str]:
        """
        Get a file path from the context, typically from a watcher service.
        
        Args:
            context: WorkflowContext object
            service_type: Type of service that should have provided the file path
            
        Returns:
            File path if found, None otherwise
        """
        return context.get_file_path(service_type)
    
    def set_file_path_to_context(self, context: WorkflowContext, file_path: str, 
                                service_type: Optional[str] = None) -> None:
        """
        Set a file path in the context for downstream services to use.
        
        Args:
            context: WorkflowContext object
            file_path: Path to the file
            service_type: Type of service setting the file path (defaults to self.service_type)
        """
        if service_type is None:
            service_type = self.service_type
        context.set_file_path(service_type, file_path)


