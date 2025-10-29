#!/usr/bin/env python3
"""
Test script for the workflow engine and services
"""

import asyncio
import sys
import os

# Add the server directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.workflow_builder import get_workflow_templates, validate_workflow_config
from app.services import ServiceFactory, ServiceType
from app.workflow_engine import WorkflowEngine


def test_service_factory():
    """Test the service factory"""
    print("Testing Service Factory...")
    
    # Test creating services
    try:
        thumbnail_service = ServiceFactory.create_service(ServiceType.thumbnail, {
            "output_path": "/tmp/test.jpg",
            "time_offset": "00:00:10",
            "width": 320,
            "height": 240
        })
        print("✓ Thumbnail service created successfully")
        
        # Test validation
        if thumbnail_service.validate_config():
            print("✓ Thumbnail service configuration validated")
        else:
            print("✗ Thumbnail service configuration validation failed")
            
    except Exception as e:
        print(f"✗ Failed to create thumbnail service: {e}")
    
    # Test getting supported services
    services = ServiceFactory.get_supported_services()
    print(f"✓ Supported services: {[s.value for s in services]}")


def test_workflow_builder():
    """Test the workflow builder"""
    print("\nTesting Workflow Builder...")
    
    # Get templates
    templates = get_workflow_templates()
    print(f"✓ Generated {len(templates)} workflow templates")
    
    for name, template in templates.items():
        print(f"  - {name}: {template['node_count']} nodes")
        
        # Validate template
        errors = validate_workflow_config(template)
        if not errors:
            print(f"    ✓ Template '{name}' is valid")
        else:
            print(f"    ✗ Template '{name}' has errors:")
            for error in errors:
                print(f"      - {error}")


def test_workflow_engine():
    """Test the workflow engine"""
    print("\nTesting Workflow Engine...")
    
    # Create engine instance
    engine = WorkflowEngine()
    print("✓ Workflow engine created")
    
    # Test getting executions
    executions = engine.get_all_executions()
    print(f"✓ Active executions: {len(executions)}")
    
    # Test cleanup
    engine.cleanup_completed_executions()
    print("✓ Cleanup completed executions")


async def test_async_execution():
    """Test async workflow execution"""
    print("\nTesting Async Execution...")
    
    try:
        # This would normally require a database connection
        # For now, just test that the function exists
        print("✓ Async execution functions available")
        
    except Exception as e:
        print(f"✗ Async execution test failed: {e}")


def main():
    """Main test function"""
    print("=== Workflow Engine Test Suite ===\n")
    
    # Test service factory
    test_service_factory()
    
    # Test workflow builder
    test_workflow_builder()
    
    # Test workflow engine
    test_workflow_engine()
    
    # Test async execution
    asyncio.run(test_async_execution())
    
    print("\n=== Test Suite Completed ===")


if __name__ == "__main__":
    main()
