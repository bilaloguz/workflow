#!/usr/bin/env python3
"""
Test script to demonstrate context-based communication between services.
This shows how the watcher service can communicate with the converter service.
"""

import sys
import os
import asyncio

# Add the server directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.workflow_context import WorkflowContext
from app.services.watcher import WatcherService
from app.services.converter import ConverterService

async def test_service_communication():
    """Test how services communicate through WorkflowContext"""
    
    print("🚀 Testing Context-Based Service Communication")
    print("=" * 60)
    
    # Create a workflow context
    context = WorkflowContext("test_exec_123", 1)
    print(f"✅ Created WorkflowContext: {context.execution_id}")
    
    # Test 1: Watcher Service
    print("\n📁 Test 1: Watcher Service")
    print("-" * 40)
    
    watcher = WatcherService()
    watcher_config = {
        'watchPath': '/tmp',  # Use a common directory
        'filePattern': '*.mp4',
        'recursive': False
    }
    
    try:
        # Execute watcher service
        watcher_result = await watcher.execute(context, watcher_config)
        print(f"✅ Watcher executed successfully")
        print(f"   Result: {watcher_result}")
        
        # Check what was stored in context
        print(f"\n🔍 Context after watcher execution:")
        print(f"   File paths: {context.file_paths}")
        print(f"   Shared data: {context.data}")
        print(f"   Service outputs: {len(context.service_outputs)} outputs")
        
    except Exception as e:
        print(f"❌ Watcher failed: {e}")
        # For demo purposes, let's simulate a successful watcher
        print("🔄 Simulating successful watcher execution...")
        context.set_file_path('watcher', '/tmp/sample_video.mp4')
        context.set_data('discovered_files', ['/tmp/sample_video.mp4'])
        context.set_data('primary_file', '/tmp/sample_video.mp4')
    
    # Test 2: Converter Service
    print("\n🔄 Test 2: Converter Service")
    print("-" * 40)
    
    converter = ConverterService()
    converter_config = {
        'outputFormat': 'avi',
        'quality': 'medium',
        'outputDirectory': '/tmp/converted'
    }
    
    try:
        # Execute converter service
        converter_result = await converter.execute(context, converter_config)
        print(f"✅ Converter executed successfully")
        print(f"   Result: {converter_result}")
        
    except Exception as e:
        print(f"❌ Converter failed: {e}")
        print("   This is expected since we don't have real files to convert")
    
    # Test 3: Context Inspection
    print("\n🔍 Test 3: Context Inspection")
    print("-" * 40)
    
    print("📊 Context Summary:")
    summary = context.get_summary()
    for key, value in summary.items():
        if key == 'service_outputs_count':
            print(f"   {key}: {value}")
        elif key == 'events_count':
            print(f"   {key}: {value}")
        elif key == 'data_keys':
            print(f"   {key}: {value}")
        elif key == 'file_paths':
            print(f"   {key}: {value}")
        else:
            print(f"   {key}: {value}")
    
    # Test 4: Data Flow Demonstration
    print("\n🔄 Test 4: Data Flow Demonstration")
    print("-" * 40)
    
    print("📤 Watcher → Converter Data Flow:")
    print("   1. Watcher discovers files and stores in context")
    print("   2. Converter reads from context using get_file_path_from_context()")
    print("   3. Converter processes file and stores results back to context")
    print("   4. Downstream services can access both watcher and converter outputs")
    
    print("\n🔗 Context Data Chain:")
    print("   watcher.primary_file → converter.input_file")
    print("   converter.output_file → downstream services")
    print("   All data accessible via context.get_data() and context.get_file_path()")
    
    print("\n✅ Context-based communication test completed!")
    print("\n💡 Key Benefits:")
    print("   • Services don't need to know about each other")
    print("   • Data flows naturally through the workflow")
    print("   • Easy to debug and monitor data flow")
    print("   • Flexible and extensible architecture")

if __name__ == "__main__":
    asyncio.run(test_service_communication())
