"""
Database service - Stores workflow execution results and metadata in database.
Receives data from upstream services via WorkflowContext.
"""

import os
import json
import time
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from .base import BaseService, ServiceExecutionError


class DatabaseService(BaseService):
    """Service that stores workflow execution results in database"""
    
    def __init__(self):
        super().__init__("database")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate database service configuration"""
        # This service doesn't require specific configuration fields
        # It will store whatever data is available in the context
        return True
    
    def execute(self, context, config: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the database service"""
        start_time = time.time()
        
        try:
            # Log execution start
            self.log_execution_start(context, config)
            
            # Validate configuration
            self.validate_config(config)
            
            self.log_info(context, "Storing workflow execution data to database")
            
            # Get configuration parameters
            table_name = config.get('tableName', 'workflow_results')
            include_metadata = config.get('includeMetadata', True)
            include_files = config.get('includeFiles', True)
            include_service_outputs = config.get('includeServiceOutputs', True)
            
            # Collect data to store
            data_to_store = self._collect_context_data(
                context, include_metadata, include_files, include_service_outputs
            )
            
            # Store data in database (simulated for now)
            # In a real implementation, this would use SQLAlchemy models
            stored_data = self._store_data_in_database(data_to_store, table_name)
            
            # Store output information in context for downstream services
            self.set_output_to_context(context, 'database_table', table_name)
            self.set_output_to_context(context, 'stored_records', len(stored_data))
            self.set_output_to_context(context, 'data_summary', data_to_store)
            
            execution_time = time.time() - start_time
            
            result_data = {
                'status': 'success',
                'message': f'Successfully stored workflow data in database table: {table_name}',
                'table_name': table_name,
                'stored_records': len(stored_data),
                'include_metadata': include_metadata,
                'include_files': include_files,
                'include_service_outputs': include_service_outputs,
                'execution_time': execution_time,
                'data_summary': data_to_store
            }
            
            # Log success
            self.log_execution_success(context, result_data, execution_time)
            
            return result_data
            
        except Exception as e:
            execution_time = time.time() - start_time
            self.log_execution_failure(context, e, execution_time)
            raise ServiceExecutionError(f"Database service failed: {str(e)}")
    
    def _collect_context_data(self, context, include_metadata: bool, 
                             include_files: bool, include_service_outputs: bool) -> Dict[str, Any]:
        """Collect relevant data from the workflow context"""
        data = {
            'execution_id': context.execution_id,
            'workflow_id': context.workflow_id,
            'created_at': context.created_at.isoformat(),
            'timestamp': time.time()
        }
        
        # Add metadata if requested
        if include_metadata:
            data['metadata'] = context.metadata
        
        # Add file paths if requested
        if include_files:
            data['file_paths'] = context.file_paths
        
        # Add service outputs if requested
        if include_service_outputs:
            data['service_outputs'] = {}
            for node_id, output in context.service_outputs.items():
                data['service_outputs'][str(node_id)] = {
                    'service_type': output.service_type,
                    'status': output.status,
                    'timestamp': output.timestamp.isoformat(),
                    'execution_time': output.execution_time,
                    'data_keys': list(output.data.keys()) if output.data else []
                }
        
        # Add shared data
        data['shared_data'] = context.data
        
        # Add events summary
        data['events_count'] = len(context.events)
        data['events_summary'] = [
            {
                'type': event['type'],
                'timestamp': event['timestamp']
            }
            for event in context.events
        ]
        
        return data
    
    def _store_data_in_database(self, data: Dict[str, Any], table_name: str) -> list:
        """Store data in database (simulated implementation)"""
        # This is a simulated database storage
        # In a real implementation, you would:
        # 1. Create appropriate database models
        # 2. Use SQLAlchemy to insert/update records
        # 3. Handle database transactions and rollbacks
        
        stored_records = []
        
        # Simulate storing main workflow record
        main_record = {
            'id': f"wf_{data['execution_id']}",
            'table': table_name,
            'type': 'workflow_execution',
            'data': data
        }
        stored_records.append(main_record)
        
        # Simulate storing service output records
        if 'service_outputs' in data:
            for node_id, output in data['service_outputs'].items():
                service_record = {
                    'id': f"svc_{data['execution_id']}_{node_id}",
                    'table': f"{table_name}_services",
                    'type': 'service_output',
                    'data': {
                        'execution_id': data['execution_id'],
                        'node_id': node_id,
                        **output
                    }
                }
                stored_records.append(service_record)
        
        # Simulate storing file records
        if 'file_paths' in data:
            for service_type, file_path in data['file_paths'].items():
                file_record = {
                    'id': f"file_{data['execution_id']}_{service_type}",
                    'table': f"{table_name}_files",
                    'type': 'file_path',
                    'data': {
                        'execution_id': data['execution_id'],
                        'service_type': service_type,
                        'file_path': file_path
                    }
                }
                stored_records.append(file_record)
        
        return stored_records
    
    def get_data_summary_from_context(self, context) -> Dict[str, Any]:
        """
        Get a summary of all data available in the context.
        This is useful for understanding what data can be stored.
        """
        return {
            'execution_id': context.execution_id,
            'workflow_id': context.workflow_id,
            'data_keys': list(context.data.keys()),
            'file_paths': context.file_paths,
            'service_outputs_count': len(context.service_outputs),
            'events_count': len(context.events),
            'metadata_keys': list(context.metadata.keys())
        }


