"""
FTP service - Uploads files to FTP servers.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import ftplib
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class FTPService(BaseService):
    """Service that uploads files to FTP servers"""
    
    def __init__(self):
        super().__init__("ftp")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate FTP configuration"""
        required_fields = ['host', 'username', 'password', 'remotePath']
        
        for field in required_fields:
            if field not in config:
                raise ServiceExecutionError(f"Missing required field: {field}")
        
        # Validate host format
        host = config['host']
        if not host or not isinstance(host, str):
            raise ServiceExecutionError("Invalid host format")
        
        # Validate credentials
        username = config['username']
        password = config['password']
        if not username or not password:
            raise ServiceExecutionError("Username and password are required")
        
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the FTP service"""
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
            
            self.log_info(context, f"Uploading file to FTP: {input_file}")
            
            # Get configuration parameters
            host = config['host']
            username = config['username']
            password = config['password']
            remote_path = config['remotePath']
            port = config.get('port', 21)
            use_tls = config.get('useTLS', False)
            passive_mode = config.get('passiveMode', True)
            
            # Connect to FTP server
            ftp = self._connect_ftp(host, username, password, port, use_tls, passive_mode)
            
            try:
                # Upload the file
                remote_filename = os.path.basename(input_file)
                remote_file_path = os.path.join(remote_path, remote_filename).replace('\\', '/')
                
                self.log_info(context, f"Uploading to remote path: {remote_file_path}")
                
                # Ensure remote directory exists
                self._ensure_remote_directory(ftp, remote_path)
                
                # Upload file
                with open(input_file, 'rb') as local_file:
                    ftp.storbinary(f'STOR {remote_filename}', local_file)
                
                # Verify upload
                remote_size = ftp.size(remote_filename)
                local_size = os.path.getsize(input_file)
                
                if remote_size != local_size:
                    raise ServiceExecutionError(f"File size mismatch: local {local_size}, remote {remote_size}")
                
                # Store output information in context for downstream services
                self.set_output_to_context(context, 'ftp_host', host)
                self.set_output_to_context(context, 'ftp_username', username)
                self.set_output_to_context(context, 'remote_path', remote_path)
                self.set_output_to_context(context, 'remote_filename', remote_filename)
                self.set_output_to_context(context, 'remote_file_path', remote_file_path)
                self.set_output_to_context(context, 'local_file', input_file)
                self.set_output_to_context(context, 'file_size', local_size)
                
                execution_time = time.time() - start_time
                
                result_data = {
                    'status': 'success',
                    'message': f'Successfully uploaded {input_file} to FTP server',
                    'local_file': input_file,
                    'ftp_host': host,
                    'remote_path': remote_path,
                    'remote_filename': remote_filename,
                    'remote_file_path': remote_file_path,
                    'file_size': local_size,
                    'port': port,
                    'use_tls': use_tls,
                    'passive_mode': passive_mode,
                    'execution_time': execution_time
                }
                
                # Log success
                self.log_execution_success(context, result_data, execution_time)
                
                return result_data
                
            finally:
                # Close FTP connection
                ftp.quit()
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"FTP service failed: {str(e)}")
    
    def _get_input_file_from_context(self, context) -> Optional[str]:
        """Get input file from context, trying multiple upstream services in order of preference"""
        # Priority order: converter, low_res, thumbnail, transfer, watcher
        services_to_try = ['converter', 'low_res', 'thumbnail', 'transfer', 'watcher']
        
        for service_type in services_to_try:
            file_path = self.get_file_path_from_context(context, service_type)
            if file_path:
                return file_path
        
        return None
    
    def _connect_ftp(self, host: str, username: str, password: str, 
                     port: int, use_tls: bool, passive_mode: bool) -> ftplib.FTP:
        """Connect to FTP server"""
        try:
            if use_tls:
                ftp = ftplib.FTP_TLS()
            else:
                ftp = ftplib.FTP()
            
            # Connect to server
            ftp.connect(host, port)
            
            # Login
            ftp.login(username, password)
            
            # Set passive mode if requested
            if passive_mode:
                ftp.set_pasv(True)
            
            return ftp
            
        except Exception as e:
            raise ServiceExecutionError(f"Failed to connect to FTP server {host}:{port}: {e}")
    
    def _ensure_remote_directory(self, ftp: ftplib.FTP, remote_path: str) -> None:
        """Ensure remote directory exists, create if necessary"""
        try:
            # Try to change to the directory
            ftp.cwd(remote_path)
        except ftplib.error_perm:
            # Directory doesn't exist, create it
            path_parts = remote_path.split('/')
            current_path = ""
            
            for part in path_parts:
                if part:
                    current_path += "/" + part
                    try:
                        ftp.cwd(current_path)
                    except ftplib.error_perm:
                        try:
                            ftp.mkd(current_path)
                            ftp.cwd(current_path)
                        except ftplib.error_perm as e:
                            raise ServiceExecutionError(f"Failed to create remote directory {current_path}: {e}")
    
    def get_input_from_context(self, context, preferred_service: str = 'converter') -> Optional[str]:
        """
        Get the input file path from context, with preference for a specific service.
        
        Args:
            context: WorkflowContext object
            preferred_service: Preferred service to get file from
            
        Returns:
            File path if found, None otherwise
        """
        # Try preferred service first
        file_path = self.get_file_path_from_context(context, preferred_service)
        if file_path:
            return file_path
        
        # Fall back to general search
        return self._get_input_file_from_context(context)


