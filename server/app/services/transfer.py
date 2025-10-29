"""
Transfer service - Moves or copies files between locations.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import shutil
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class TransferService(BaseService):
    """Service that moves or copies files between locations"""
    
    def __init__(self):
        super().__init__("transfer")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate transfer configuration"""
        required_fields = ['destinationPath']
        
        for field in required_fields:
            if field not in config:
                raise ServiceExecutionError(f"Missing required field: {field}")
        
        destination_path = config['destinationPath']
        
        # Check if destination directory can be created or is writable
        try:
            if os.path.exists(destination_path):
                if not os.access(destination_path, os.W_OK):
                    raise ServiceExecutionError(f"Destination path is not writable: {destination_path}")
            else:
                # Try to create the directory
                os.makedirs(destination_path, exist_ok=True)
        except Exception as e:
            raise ServiceExecutionError(f"Cannot access or create destination path {destination_path}: {e}")
        
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the transfer service"""
        start_time = time.time()
        
        try:
            # Log execution start
            self.log_execution_start(context, config)
            
            # Validate configuration
            self.validate_config(config)
            
            # Get input file from context (try multiple upstream services)
            input_file = self._get_input_file_from_context(context)
            if not input_file:
                raise ServiceExecutionError("No input file found in context. Ensure an upstream service runs first.")
            
            # Validate input file exists
            if not os.path.exists(input_file):
                raise ServiceExecutionError(f"Input file does not exist: {input_file}")
            
            self.log_info(context, f"Transferring file: {input_file}")
            
            # Get configuration parameters
            destination_path = config['destinationPath']
            operation = config.get('operation', 'copy')  # 'copy' or 'move'
            overwrite = config.get('overwrite', True)
            preserve_metadata = config.get('preserveMetadata', True)
            
            # Ensure destination directory exists
            os.makedirs(destination_path, exist_ok=True)
            
            # Generate destination filename
            input_basename = os.path.basename(input_file)
            destination_file = os.path.join(destination_path, input_basename)
            
            # Check if destination file exists
            if os.path.exists(destination_file) and not overwrite:
                raise ServiceExecutionError(f"Destination file already exists and overwrite is disabled: {destination_file}")
            
            # Perform the transfer operation
            if operation == 'move':
                self._move_file(input_file, destination_file, preserve_metadata)
            else:  # copy
                self._copy_file(input_file, destination_file, preserve_metadata)
            
            # Verify transfer was successful
            if not os.path.exists(destination_file):
                raise ServiceExecutionError("Transfer completed but destination file was not created")
            
            # Store output information in context for downstream services
            self.set_file_path_to_context(context, destination_file)
            self.set_output_to_context(context, 'transferred_file', destination_file)
            self.set_output_to_context(context, 'source_file', input_file)
            self.set_output_to_context(context, 'destination_path', destination_path)
            self.set_output_to_context(context, 'operation', operation)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully {operation}ed {input_file} to {destination_file}',
                'source_file': input_file,
                'destination_file': destination_file,
                'destination_path': destination_path,
                'operation': operation,
                'overwrite': overwrite,
                'preserve_metadata': preserve_metadata,
                'execution_time': execution_time
            }
            
            # Log success
            self.log_execution_success(context, result_data, execution_time)
            
            return result_data
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"Transfer service failed: {str(e)}")
    
    def _get_input_file_from_context(self, context) -> Optional[str]:
        """Get input file from context, trying multiple upstream services in order of preference"""
        # Priority order: converter, thumbnail, watcher
        services_to_try = ['converter', 'thumbnail', 'watcher']
        
        for service_type in services_to_try:
            file_path = self.get_file_path_from_context(context, service_type)
            if file_path:
                return file_path
        
        return None
    
    def _copy_file(self, source: str, destination: str, preserve_metadata: bool) -> None:
        """Copy a file with optional metadata preservation"""
        try:
            if preserve_metadata:
                shutil.copy2(source, destination)
            else:
                shutil.copy(source, destination)
        except Exception as e:
            raise ServiceExecutionError(f"Failed to copy file: {e}")
    
    def _move_file(self, source: str, destination: str, preserve_metadata: bool) -> None:
        """Move a file with optional metadata preservation"""
        try:
            if preserve_metadata:
                shutil.move(source, destination)
            else:
                # For non-preserve case, we'll copy then delete
                shutil.copy(source, destination)
                os.remove(source)
        except Exception as e:
            raise ServiceExecutionError(f"Failed to move file: {e}")
    
    def get_source_file_from_context(self, context) -> Optional[str]:
        """
        Get the source file path from context.
        This is a convenience method for getting the file to transfer.
        """
        return self._get_input_file_from_context(context)


