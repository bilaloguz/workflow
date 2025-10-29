"""
Thumbnail service - Generates thumbnail images from video files.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import subprocess
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class ThumbnailService(BaseService):
    """Service that generates thumbnail images from video files"""
    
    def __init__(self):
        super().__init__("thumbnail")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate thumbnail configuration"""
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
        """Execute the thumbnail service"""
        start_time = time.time()
        
        try:
            # Log execution start
            self.log_execution_start(context, config)
            
            # Validate configuration
            self.validate_config(config)
            
            # Get input file from context (try converter first, then watcher)
            input_file = self.get_file_path_from_context(context, 'converter')
            if not input_file:
                input_file = self.get_file_path_from_context(context, 'watcher')
            
            if not input_file:
                raise ServiceExecutionError("No input file found in context. Ensure converter or watcher service runs first.")
            
            # Validate input file exists
            if not os.path.exists(input_file):
                raise ServiceExecutionError(f"Input file does not exist: {input_file}")
            
            self.log_info(context, f"Generating thumbnail from: {input_file}")
            
            # Get configuration parameters
            output_format = config['outputFormat']
            output_quality = config.get('quality', 'medium')
            output_directory = config.get('outputDirectory', os.path.dirname(input_file))
            time_position = config.get('timePosition', '00:00:05')  # Default to 5 seconds
            width = config.get('width', 320)
            height = config.get('height', 240)
            
            # Ensure output directory exists
            os.makedirs(output_directory, exist_ok=True)
            
            # Generate output filename
            input_basename = os.path.splitext(os.path.basename(input_file))[0]
            output_filename = f"{input_basename}_thumb.{output_format}"
            output_path = os.path.join(output_directory, output_filename)
            
            # Build ffmpeg command for thumbnail generation
            ffmpeg_cmd = self._build_ffmpeg_command(
                input_file, output_path, output_format, time_position, width, height
            )
            
            self.log_info(context, f"Running ffmpeg command: {' '.join(ffmpeg_cmd)}")
            
            # Execute thumbnail generation
            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Verify output file was created
            if not os.path.exists(output_path):
                raise ServiceExecutionError("Thumbnail generation completed but output file was not created")
            
            # Store output information in context for downstream services
            self.set_file_path_to_context(context, output_path)
            self.set_output_to_context(context, 'thumbnail_file', output_path)
            self.set_output_to_context(context, 'input_file', input_file)
            self.set_output_to_context(context, 'thumbnail_format', output_format)
            self.set_output_to_context(context, 'thumbnail_dimensions', f"{width}x{height}")
            self.set_output_to_context(context, 'time_position', time_position)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully generated thumbnail from {input_file}',
                'input_file': input_file,
                'thumbnail_file': output_path,
                'thumbnail_format': output_format,
                'thumbnail_dimensions': f"{width}x{height}",
                'time_position': time_position,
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
            raise ServiceExecutionError(f"Thumbnail service failed: {str(e)}")
    
    def _build_ffmpeg_command(self, input_file: str, output_file: str, 
                             output_format: str, time_position: str, 
                             width: int, height: int) -> list:
        """Build the ffmpeg command for thumbnail generation"""
        base_cmd = [
            'ffmpeg', '-y',  # -y overwrites output files
            '-ss', time_position,  # Seek to specific time
            '-i', input_file,  # Input file
            '-vframes', '1',  # Extract only 1 frame
            '-vf', f'scale={width}:{height}',  # Scale to specified dimensions
            '-q:v', '2'  # High quality for thumbnail
        ]
        
        # Add output file
        base_cmd.append(output_file)
        
        return base_cmd
    
    def get_input_from_context(self, context, preferred_service: str = 'converter') -> Optional[str]:
        """
        Get the input file path from context, with preference for a specific service.
        
        Args:
            context: WorkflowContext object
            preferred_service: Preferred service to get file from ('converter' or 'watcher')
            
        Returns:
            File path if found, None otherwise
        """
        # Try preferred service first
        if preferred_service == 'converter':
            file_path = self.get_file_path_from_context(context, 'converter')
            if file_path:
                return file_path
        
        # Fall back to watcher
        return self.get_file_path_from_context(context, 'watcher')


