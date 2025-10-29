"""
MediaInfo service - Extracts metadata from media files.
Receives input file paths from upstream services via WorkflowContext.
"""

import os
import subprocess
import json
import time
from typing import Dict, Any, Optional
from .base import BaseService, ServiceExecutionError


class MediaInfoService(BaseService):
    """Service that extracts metadata from media files using MediaInfo"""
    
    def __init__(self):
        super().__init__("mediainfo")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate MediaInfo configuration"""
        # Check if MediaInfo is available
        try:
            subprocess.run(['mediainfo', '--version'], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise ServiceExecutionError("MediaInfo is not available on the system")
        
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the MediaInfo service"""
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
            
            self.log_info(context, f"Extracting metadata from: {input_file}")
            
            # Get configuration parameters
            output_format = config.get('outputFormat', 'json')
            include_technical = config.get('includeTechnical', True)
            include_tags = config.get('includeTags', True)
            include_cover_art = config.get('includeCoverArt', False)
            output_directory = config.get('outputDirectory', os.path.dirname(input_file))
            
            # Ensure output directory exists
            os.makedirs(output_directory, exist_ok=True)
            
            # Build MediaInfo command
            mediainfo_cmd = self._build_mediainfo_command(
                input_file, output_format, include_technical, include_tags, include_cover_art
            )
            
            self.log_info(context, f"Running MediaInfo command: {' '.join(mediainfo_cmd)}")
            
            # Execute MediaInfo
            result = subprocess.run(
                mediainfo_cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse the output
            metadata = self._parse_mediainfo_output(result.stdout, output_format)
            
            # Generate output filename for metadata
            input_basename = os.path.splitext(os.path.basename(input_file))[0]
            metadata_filename = f"{input_basename}_metadata.{output_format}"
            metadata_path = os.path.join(output_directory, metadata_filename)
            
            # Save metadata to file
            self._save_metadata(metadata, metadata_path, output_format)
            
            # Store output information in context for downstream services
            self.set_output_to_context(context, 'metadata', metadata)
            self.set_output_to_context(context, 'metadata_file', metadata_path)
            self.set_output_to_context(context, 'input_file', input_file)
            self.set_output_to_context(context, 'output_format', output_format)
            self.set_output_to_context(context, 'include_technical', include_technical)
            self.set_output_to_context(context, 'include_tags', include_tags)
            self.set_output_to_context(context, 'include_cover_art', include_cover_art)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully extracted metadata from {input_file}',
                'input_file': input_file,
                'metadata': metadata,
                'metadata_file': metadata_path,
                'output_format': output_format,
                'include_technical': include_technical,
                'include_tags': include_tags,
                'include_cover_art': include_cover_art,
                'output_directory': output_directory,
                'execution_time': execution_time,
                'mediainfo_output': result.stdout
            }
            
            # Log success
            self.log_execution_success(context, result_data, execution_time)
            
            return result_data
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"MediaInfo service failed: {str(e)}")
    
    def _get_input_file_from_context(self, context) -> Optional[str]:
        """Get input file from context, trying multiple upstream services in order of preference"""
        # Priority order: converter, low_res, thumbnail, watcher
        services_to_try = ['converter', 'low_res', 'thumbnail', 'watcher']
        
        for service_type in services_to_try:
            file_path = self.get_file_path_from_context(context, service_type)
            if file_path:
                return file_path
        
        return None
    
    def _build_mediainfo_command(self, input_file: str, output_format: str, 
                                include_technical: bool, include_tags: bool, 
                                include_cover_art: bool) -> list:
        """Build the MediaInfo command"""
        base_cmd = ['mediainfo']
        
        # Add output format
        if output_format == 'json':
            base_cmd.append('--Output=JSON')
        elif output_format == 'xml':
            base_cmd.append('--Output=XML')
        elif output_format == 'csv':
            base_cmd.append('--Output=CSV')
        else:
            base_cmd.append('--Output=JSON')  # Default to JSON
        
        # Add technical details if requested
        if include_technical:
            base_cmd.extend(['--Full'])
        
        # Add tags if requested
        if include_tags:
            base_cmd.extend(['--Inform=General;%Tags%'])
        
        # Add cover art if requested
        if include_cover_art:
            base_cmd.extend(['--Cover_Data=base64'])
        
        # Add input file
        base_cmd.append(input_file)
        
        return base_cmd
    
    def _parse_mediainfo_output(self, output: str, output_format: str) -> Dict[str, Any]:
        """Parse MediaInfo output based on format"""
        try:
            if output_format == 'json':
                return json.loads(output)
            elif output_format == 'xml':
                # For XML, we'll return the raw output for now
                # Could add XML parsing if needed
                return {'raw_xml': output}
            elif output_format == 'csv':
                # For CSV, we'll return the raw output for now
                # Could add CSV parsing if needed
                return {'raw_csv': output}
            else:
                return {'raw_output': output}
        except json.JSONDecodeError as e:
            # If JSON parsing fails, return raw output
            return {'raw_output': output, 'parse_error': str(e)}
    
    def _save_metadata(self, metadata: Dict[str, Any], output_path: str, output_format: str) -> None:
        """Save metadata to file"""
        try:
            if output_format == 'json':
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=2, ensure_ascii=False)
            else:
                # For other formats, save raw output
                with open(output_path, 'w', encoding='utf-8') as f:
                    if isinstance(metadata, dict) and 'raw_output' in metadata:
                        f.write(metadata['raw_output'])
                    else:
                        f.write(str(metadata))
        except Exception as e:
            raise ServiceExecutionError(f"Failed to save metadata to {output_path}: {e}")
    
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


