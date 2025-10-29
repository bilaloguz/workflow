"""
Workflow execution engine that orchestrates service execution and manages context.
"""

import asyncio
import uuid
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from .models import Workflow, WorkflowNode
from .services.factory import ServiceFactory
from .services.base import ServiceExecutionError
from .workflow_context import WorkflowContext
from .logging_service import db_logger


class WorkflowExecution:
    """Manages the execution of a single workflow"""
    
    def __init__(self, db: Session, workflow_id: int, verbose: bool = False):
        self.db = db
        self.workflow_id = workflow_id
        self.verbose = verbose
        self.execution_id = str(uuid.uuid4())
        
        # Get workflow and nodes
        self.workflow = db.query(Workflow).filter(Workflow.id == workflow_id).first()
        if not self.workflow:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        self.nodes = db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id).all()
        if not self.nodes:
            raise ValueError(f"No nodes found for workflow {workflow_id}")
        
        # Create workflow context for service communication
        self.context = WorkflowContext(self.execution_id, workflow_id)
        
        # Set metadata
        self.context.set_metadata('workflow_name', self.workflow.name)
        self.context.set_metadata('node_count', len(self.nodes))
    
    async def execute(self, input_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Execute the workflow"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Log workflow start
            db_logger.log_info(
                message=f"Starting workflow execution: {self.workflow.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'workflow_id': self.workflow_id,
                    'node_count': len(self.nodes),
                    'input_data': input_data
                }
            )
            
            # Store input data in context
            if input_data:
                self.context.set_metadata('input_data', input_data)
            
            # Find the starting node (first node in the workflow)
            start_node = self.nodes[0]
            
            # Execute the workflow starting from the first node
            result = await self._execute_workflow_async(start_node)
            
            execution_time = asyncio.get_event_loop().time() - start_time
            
            # Log workflow completion
            db_logger.log_info(
                message=f"Workflow execution completed: {self.workflow.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'execution_time': execution_time,
                    'result': result,
                    'context_summary': self.context.get_summary()
                }
            )
            
            return {
                'status': 'success',
                'execution_id': self.execution_id,
                'workflow_name': self.workflow.name,
                'execution_time': execution_time,
                'result': result,
                'context_summary': self.context.get_summary()
            }
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            
            db_logger.log_error(
                message=f"Workflow execution failed: {self.workflow.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'error': str(e),
                    'execution_time': execution_time
                }
            )
            
            raise ServiceExecutionError(f"Workflow execution failed: {str(e)}")
    
    async def _execute_workflow_async(self, start_node: WorkflowNode) -> Dict[str, Any]:
        """Execute the workflow starting from a specific node"""
        try:
            result = await self._execute_node(start_node)
            return result
        except Exception as e:
            db_logger.log_error(
                message=f"Workflow execution failed at node {start_node.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={'error': str(e), 'node_id': start_node.id}
            )
            raise
    
    async def _execute_node(self, node: WorkflowNode) -> Dict[str, Any]:
        """Execute a single workflow node"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Log node execution start
            db_logger.log_info(
                message=f"Executing node: {node.name} ({node.service_type})",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'node_id': node.id,
                    'service_type': node.service_type,
                    'config': node.config
                }
            )
            
            # Create service instance
            service = ServiceFactory.create_service(node.service_type)
            
            # Execute the service with context
            result = await service.execute(self.context, node.config)
            
            # Store service output in context
            self.context.set_service_output(
                node_id=node.id,
                service_type=node.service_type,
                status=result.get('status', 'unknown'),
                data=result,
                execution_time=asyncio.get_event_loop().time() - start_time
            )
            
            # Log node execution success
            db_logger.log_info(
                message=f"Node completed successfully: {node.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'node_id': node.id,
                    'result': result,
                    'execution_time': asyncio.get_event_loop().time() - start_time
                }
            )
            
            # Determine next node based on result
            if result.get('status') == 'success' and node.on_success_node_id:
                next_node = self._get_node_by_id(node.on_success_node_id)
                if next_node:
                    return await self._execute_node(next_node)
                else:
                    db_logger.log_warning(
                        message=f"Success node {node.on_success_node_id} not found",
                        execution_id=self.execution_id,
                        workflow_id=self.workflow_id,
                        service_type='workflow_engine',
                        details={'node_id': node.id}
                    )
            
            elif result.get('status') == 'failure' and node.on_failure_node_id:
                next_node = self._get_node_by_id(node.on_failure_node_id)
                if next_node:
                    return await self._execute_node(next_node)
                else:
                    db_logger.log_warning(
                        message=f"Failure node {node.on_failure_node_id} not found",
                        execution_id=self.execution_id,
                        workflow_id=self.workflow_id,
                        service_type='workflow_engine',
                        details={'node_id': node.id}
                    )
            
            # Return the final result
            return result
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            
            # Store failure in context
            self.context.set_service_output(
                node_id=node.id,
                service_type=node.service_type,
                status='failure',
                data={'error': str(e)},
                error_message=str(e),
                execution_time=execution_time
            )
            
            # Log node execution failure
            db_logger.log_error(
                message=f"Node execution failed: {node.name}",
                execution_id=self.execution_id,
                workflow_id=self.workflow_id,
                service_type='workflow_engine',
                details={
                    'node_id': node.id,
                    'error': str(e),
                    'execution_time': execution_time
                }
            )
            
            # Try to execute failure node if configured
            if node.on_failure_node_id:
                try:
                    next_node = self._get_node_by_id(node.on_failure_node_id)
                    if next_node:
                        return await self._execute_node(next_node)
                except Exception as failure_error:
                    db_logger.log_error(
                        message=f"Failure node execution also failed: {next_node.name}",
                        execution_id=self.execution_id,
                        workflow_id=self.workflow_id,
                        service_type='workflow_engine',
                        details={'error': str(failure_error)}
                    )
            
            raise ServiceExecutionError(f"Node {node.name} execution failed: {str(e)}")
    
    def _get_node_by_id(self, node_id: int) -> Optional[WorkflowNode]:
        """Get a workflow node by ID"""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None


async def execute_workflow(workflow_id: int, input_data: Optional[Dict[str, Any]] = None, 
                          verbose: bool = False, db: Optional[Session] = None) -> Dict[str, Any]:
    """
    Execute a workflow with the given ID.
    
    Args:
        workflow_id: ID of the workflow to execute
        input_data: Optional input data for the workflow
        verbose: Whether to enable verbose logging
        db: Database session (will create one if not provided)
    
    Returns:
        Execution result dictionary
    """
    if db is None:
        from .db import SessionLocal
        db = SessionLocal()
        try:
            execution = WorkflowExecution(db, workflow_id, verbose)
            return await execution.execute(input_data)
        finally:
            db.close()
    else:
        execution = WorkflowExecution(db, workflow_id, verbose)
        return await execution.execute(input_data)
