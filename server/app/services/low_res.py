"""
Low Resolution service - Creates low-resolution versions of video files.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import subprocess
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class LowResService(BaseService):
    """Service that creates low-resolution versions of video files"""
    
    def __init__(self):
        super().__init__("low_res")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate low resolution configuration"""
        required_fields = ['outputFormat']
        
        for field in required_fields:
            if field not in config:
                raise ServiceExecutionError(f"Missing required field: {field}")
        
        # Check if ffmpeg is available
        try:
            subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise ServiceExecutionError("ffmpeg is not available on the system")
        
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the low resolution service"""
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
            
            self.log_info(context, f"Creating low-resolution version of: {input_file}")
            
            # Get configuration parameters
            output_format = config['outputFormat']
            quality = config.get('quality', 'low')
            output_directory = config.get('outputDirectory', os.path.dirname(input_file))
            resolution = config.get('resolution', '480p')  # Default to 480p
            bitrate = config.get('bitrate', '500k')  # Default to 500kbps
            
            # Ensure output directory exists
            os.makedirs(output_directory, exist_ok=True)
            
            # Generate output filename
            input_basename = os.path.splitext(os.path.basename(input_file))[0]
            output_filename = f"{input_basename}_lowres.{output_format}"
            output_path = os.path.join(output_directory, output_filename)
            
            # Build ffmpeg command for low-resolution conversion
            ffmpeg_cmd = self._build_ffmpeg_command(
                input_file, output_path, output_format, resolution, bitrate, quality
            )
            
            self.log_info(context, f"Running ffmpeg command: {' '.join(ffmpeg_cmd)}")
            
            # Execute low-resolution conversion
            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Verify output file was created
            if not os.path.exists(output_path):
                raise ServiceExecutionError("Low-resolution conversion completed but output file was not created")
            
            # Store output information in context for downstream services
            self.set_file_path_to_context(context, output_path)
            self.set_output_to_context(context, 'lowres_file', output_path)
            self.set_output_to_context(context, 'input_file', input_file)
            self.set_output_to_context(context, 'output_format', output_format)
            self.set_output_to_context(context, 'resolution', resolution)
            self.set_output_to_context(context, 'bitrate', bitrate)
            self.set_output_to_context(context, 'quality', quality)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully created low-resolution version of {input_file}',
                'input_file': input_file,
                'lowres_file': output_path,
                'output_format': output_format,
                'resolution': resolution,
                'bitrate': bitrate,
                'quality': quality,
                'output_directory': output_directory,
                'execution_time': execution_time,
                'ffmpeg_output': result.stdout
            }
            
            # Log success
            self.log_execution_success(context, result_data, execution_time)
            
            return result_data
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"Low-resolution service failed: {str(e)}")
    
    def _get_input_file_from_context(self, context) -> Optional[str]:
        """Get input file from context, trying multiple upstream services in order of preference"""
        # Priority order: converter, thumbnail, watcher
        services_to_try = ['converter', 'thumbnail', 'watcher']
        
        for service_type in services_to_try:
            file_path = self.get_file_path_from_context(context, service_type)
            if file_path:
                return file_path
        
        return None
    
    def _build_ffmpeg_command(self, input_file: str, output_file: str, 
                             output_format: str, resolution: str, 
                             bitrate: str, quality: str) -> list:
        """Build the ffmpeg command for low-resolution conversion"""
        base_cmd = ['ffmpeg', '-y', '-i', input_file]
        
        # Add resolution scaling
        if resolution == '480p':
            base_cmd.extend(['-vf', 'scale=854:480'])
        elif resolution == '360p':
            base_cmd.extend(['-vf', 'scale=640:360'])
        elif resolution == '240p':
            base_cmd.extend(['-vf', 'scale=426:240'])
        else:
            # Custom resolution
            base_cmd.extend(['-vf', f'scale={resolution}'])
        
        # Add video codec settings based on quality
        if quality == 'high':
            base_cmd.extend(['-c:v', 'libx264', '-preset', 'medium', '-crf', '28'])
        elif quality == 'medium':
            base_cmd.extend(['-c:v', 'libx264', '-preset', 'fast', '-crf', '30'])
        else:  # low
            base_cmd.extend(['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '32'])
        
        # Add audio codec (lower quality for low-res)
        base_cmd.extend(['-c:a', 'aac', '-b:a', '64k'])
        
        # Add bitrate control
        base_cmd.extend(['-b:v', bitrate])
        
        # Add output file
        base_cmd.append(output_file)
        
        return base_cmd
    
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


