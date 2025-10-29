"""
Converter service - Converts media files between different formats.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import subprocess
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class ConverterService(BaseService):
    """Service that converts media files between formats"""
    
    def __init__(self):
        super().__init__("converter")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate converter configuration"""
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
        """Execute the converter service"""
        start_time = time.time()
        
        try:
            # Log execution start
            self.log_execution_start(context, config)
            
            # Validate configuration
            self.validate_config(config)
            
            # Get input file from context (from watcher service)
            input_file = self.get_file_path_from_context(context, 'watcher')
            if not input_file:
                raise ServiceExecutionError("No input file found in context. Ensure watcher service runs first.")
            
            # Validate input file exists
            if not os.path.exists(input_file):
                raise ServiceExecutionError(f"Input file does not exist: {input_file}")
            
            self.log_info(context, f"Converting file: {input_file}")
            
            # Get configuration parameters
            output_format = config['outputFormat']
            output_quality = config.get('quality', 'medium')
            output_directory = config.get('outputDirectory', os.path.dirname(input_file))
            
            # Ensure output directory exists
            os.makedirs(output_directory, exist_ok=True)
            
            # Generate output filename
            input_basename = os.path.splitext(os.path.basename(input_file))[0]
            output_filename = f"{input_basename}.{output_format}"
            output_path = os.path.join(output_directory, output_filename)
            
            # Build ffmpeg command
            ffmpeg_cmd = self._build_ffmpeg_command(
                input_file, output_path, output_format, output_quality
            )
            
            self.log_info(context, f"Running ffmpeg command: {' '.join(ffmpeg_cmd)}")
            
            # Execute conversion
            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Verify output file was created
            if not os.path.exists(output_path):
                raise ServiceExecutionError("Conversion completed but output file was not created")
            
            # Store output information in context for downstream services
            self.set_file_path_to_context(context, output_path)
            self.set_output_to_context(context, 'converted_file', output_path)
            self.set_output_to_context(context, 'input_file', input_file)
            self.set_output_to_context(context, 'output_format', output_format)
            self.set_output_to_context(context, 'output_directory', output_directory)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully converted {input_file} to {output_format}',
                'input_file': input_file,
                'output_file': output_path,
                'output_format': output_format,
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
            raise ServiceExecutionError(f"Converter service failed: {str(e)}")
    
    def _build_ffmpeg_command(self, input_file: str, output_file: str, 
                             output_format: str, quality: str) -> list:
        """Build the ffmpeg command for conversion"""
        base_cmd = ['ffmpeg', '-i', input_file, '-y']  # -y overwrites output files
        
        # Add quality settings based on format
        if output_format.lower() in ['mp4', 'avi', 'mov']:
            if quality == 'high':
                base_cmd.extend(['-c:v', 'libx264', '-crf', '18', '-preset', 'slow'])
            elif quality == 'medium':
                base_cmd.extend(['-c:v', 'libx264', '-crf', '23', '-preset', 'medium'])
            else:  # low
                base_cmd.extend(['-c:v', 'libx264', '-crf', '28', '-preset', 'fast'])
            
            # Audio codec
            base_cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
            
        elif output_format.lower() in ['mp3', 'aac', 'wav']:
            if quality == 'high':
                base_cmd.extend(['-c:a', 'aac', '-b:a', '320k'])
            elif quality == 'medium':
                base_cmd.extend(['-c:a', 'aac', '-b:a', '192k'])
            else:  # low
                base_cmd.extend(['-c:a', 'aac', '-b:a', '128k'])
        
        # Add output file
        base_cmd.append(output_file)
        
        return base_cmd
    
    def get_input_from_watcher(self, context) -> Optional[str]:
        """
        Get the input file path from the watcher service.
        This is a convenience method for getting the primary input file.
        """
        return self.get_file_path_from_context(context, 'watcher')


