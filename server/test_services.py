#!/usr/bin/env python3
"""
Test script to verify each service works individually.
This will test service instantiation, configuration validation, and basic functionality.
"""

import sys
import os
import json
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / "app"))

from app.services.factory import ServiceFactory
from app.services.base import ServiceExecutionError

def test_service_instantiation():
    """Test that each service can be instantiated"""
    print("🔧 Testing Service Instantiation...")
    
    supported_services = ServiceFactory.get_supported_services()
    print(f"Supported services: {supported_services}")
    
    for service_type in supported_services:
        try:
            service = ServiceFactory.create_service(service_type)
            print(f"✅ {service_type}: Instantiated successfully")
        except Exception as e:
            print(f"❌ {service_type}: Failed to instantiate - {e}")
            return False
    
    return True

def test_service_config_validation():
    """Test that each service can validate configurations"""
    print("\n🔍 Testing Service Configuration Validation...")
    
    # Create a temporary directory for testing
    import tempfile
    temp_dir = tempfile.mkdtemp()
    
    # Test configurations for each service type
    test_configs = {
        'watcher': {
            'watchPath': temp_dir,  # Use actual temporary directory
            'pattern': '*',
            'recursive': True,
            'ensureComplete': True,
            'sizeCheckIntervalMs': 1000,
            'sizeStableChecks': 3,
            'ignoreExtensions': []
        },
        'converter': {
            'inputPath': '/tmp/input.mp4',
            'outputPath': '/tmp/output.mp4',
            'outputFormat': 'mp4',  # Fixed: was missing
            'crf': 25,
            'audioCodec': 'aac',
            'videoCodec': 'h264'
        },
        'thumbnail': {
            'inputPath': '/tmp/input.mp4',
            'outputFormat': 'webp',  # Fixed: was missing
            'width': 320,
            'height': 240,
            'quality': 85
        },
        'transfer': {
            'srcPath': '/tmp/source',
            'destPath': '/tmp/destination',
            'destinationPath': '/tmp/destination',  # Fixed: was missing
            'overwrite': False,
            'verifyChecksum': True
        },
        'low_res': {
            'inputPath': '/tmp/input.mp4',
            'outputPath': '/tmp/output.mp4',
            'outputFormat': 'mp4',  # Fixed: was missing
            'crf': 28,
            'resolution': '720p'
        },
        'ftp': {
            'host': 'localhost',
            'port': 21,
            'username': 'test',
            'password': 'test',
            'remotePath': '/'
        },
        'database': {
            'dbType': 'sqlite',
            'connectionString': 'sqlite:///test.db',
            'operationType': 'insert',
            'tableName': 'test_table'
        },
        'mediainfo': {
            'inputPath': '/tmp/input.mp4',
            'outputFormat': 'json',
            'metadataFields': ['format', 'duration', 'fileSize']
        }
    }
    
    all_valid = True
    
    for service_type, config in test_configs.items():
        try:
            service = ServiceFactory.create_service(service_type)
            # Test configuration validation
            service.validate_config(config)
            print(f"✅ {service_type}: Configuration validation passed")
        except Exception as e:
            print(f"❌ {service_type}: Configuration validation failed - {e}")
            all_valid = False
    
    return all_valid

def test_service_methods():
    """Test that each service has required methods"""
    print("\n📋 Testing Service Method Availability...")
    
    required_methods = ['execute', 'validate_config', 'log_info', 'log_error']
    
    all_methods_available = True
    
    for service_type in ServiceFactory.get_supported_services():
        try:
            service = ServiceFactory.create_service(service_type)
            
            for method_name in required_methods:
                if not hasattr(service, method_name):
                    print(f"❌ {service_type}: Missing method '{method_name}'")
                    all_methods_available = False
                    break
            else:
                print(f"✅ {service_type}: All required methods available")
                
        except Exception as e:
            print(f"❌ {service_type}: Failed to test methods - {e}")
            all_methods_available = False
    
    return all_methods_available

def main():
    """Run all service tests"""
    print("🚀 Starting Service Tests...\n")
    
    # Test 1: Service instantiation
    instantiation_ok = test_service_instantiation()
    
    # Test 2: Configuration validation
    config_ok = test_service_config_validation()
    
    # Test 3: Method availability
    methods_ok = test_service_methods()
    
    # Summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    print(f"Service Instantiation: {'✅ PASS' if instantiation_ok else '❌ FAIL'}")
    print(f"Configuration Validation: {'✅ PASS' if config_ok else '❌ FAIL'}")
    print(f"Method Availability: {'✅ PASS' if methods_ok else '❌ FAIL'}")
    
    if all([instantiation_ok, config_ok, methods_ok]):
        print("\n🎉 All service tests passed!")
        return True
    else:
        print("\n⚠️  Some service tests failed. Check the output above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
