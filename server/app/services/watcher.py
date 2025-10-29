"""
Watcher service - Monitors directories for new files and triggers workflow execution.
"""

import os
import time
from typing import Dict, Any, List
from .base import BaseService, ServiceExecutionError


class WatcherService(BaseService):
    """Service that watches directories for new files"""
    
    def __init__(self):
        super().__init__("watcher")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate watcher configuration"""
        required_fields = ['watchPath']
        
        for field in required_fields:
            if field not in config:
                raise ServiceExecutionError(f"Missing required field: {field}")
        
        watch_path = config['watchPath']
        if not os.path.exists(watch_path):
            raise ServiceExecutionError(f"Watch path does not exist: {watch_path}")
        
        if not os.path.isdir(watch_path):
            raise ServiceExecutionError(f"Watch path is not a directory: {watch_path}")
        
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the watcher service"""
        start_time = time.time()
        
        try:
            # Log execution start
            self.log_execution_start(context, config)
            
            # Validate configuration
            self.validate_config(config)
            
            watch_path = config['watchPath']
            file_pattern = config.get('filePattern', '*')  # Default to all files
            recursive = config.get('recursive', False)
            
            self.log_info(context, f"Watching directory: {watch_path}", 
                         file_pattern=file_pattern, recursive=recursive)
            
            # Scan for files
            discovered_files = self._scan_directory(watch_path, file_pattern, recursive)
            
            if not discovered_files:
                self.log_warning(context, "No files found in watch directory")
                return {
                    'status': 'success',
                    'message': 'No files found',
                    'files': [],
                    'file_count': 0
                }
            
            # Store file information in context for downstream services
            primary_file = discovered_files[0]  # Use first file as primary input
            self.set_file_path_to_context(context, primary_file)
            
            # Store all discovered files in context data
            self.set_output_to_context(context, 'discovered_files', discovered_files)
            self.set_output_to_context(context, 'primary_file', primary_file)
            self.set_output_to_context(context, 'watch_directory', watch_path)
            
            execution_time = time.time() - start_time
            
            result = {
                'status': 'success',
                'message': f'Discovered {len(discovered_files)} files',
                'files': discovered_files,
                'file_count': len(discovered_files),
                'primary_file': primary_file,
                'watch_directory': watch_path,
                'execution_time': execution_time
            }
            
            # Log success
            self.log_execution_success(context, result, execution_time)
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"Watcher service failed: {str(e)}")
    
    def _scan_directory(self, directory: str, pattern: str, recursive: bool) -> List[str]:
        """Scan directory for files matching the pattern"""
        files = []
        
        try:
            if recursive:
                for root, dirs, filenames in os.walk(directory):
                    # Skip hidden directories
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                    
                    for filename in filenames:
                        if self._matches_pattern(filename, pattern):
                            full_path = os.path.join(root, filename)
                            files.append(full_path)
            else:
                for filename in os.listdir(directory):
                    if self._matches_pattern(filename, pattern):
                        full_path = os.path.join(directory, filename)
                        if os.path.isfile(full_path):
                            files.append(full_path)
            
            # Sort files by modification time (newest first)
            files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
            
        except Exception as e:
            raise ServiceExecutionError(f"Error scanning directory {directory}: {str(e)}")
        
        return files
    
    def _matches_pattern(self, filename: str, pattern: str) -> bool:
        """Check if filename matches the pattern"""
        if pattern == '*':
            return True
        
        # Simple pattern matching - can be enhanced with regex
        if '*' in pattern:
            # Handle wildcard patterns like "*.mp4", "video_*", etc.
            parts = pattern.split('*')
            if len(parts) == 2:
                if parts[0] and not filename.startswith(parts[0]):
                    return False
                if parts[1] and not filename.endswith(parts[1]):
                    return False
                return True
        
        return filename == pattern


