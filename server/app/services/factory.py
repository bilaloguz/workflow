"""
Service factory for creating service instances dynamically.
"""

import importlib
from typing import Dict, Type
from .base import BaseService


class ServiceFactory:
    """Factory for creating service instances"""
    
    # Mapping of service types to module paths
    SERVICE_MAPPINGS = {
        'watcher': 'app.services.watcher.WatcherService',
        'converter': 'app.services.converter.ConverterService',
        'thumbnail': 'app.services.thumbnail.ThumbnailService',
        'transfer': 'app.services.transfer.TransferService',
        'low_res': 'app.services.low_res.LowResService',
        'ftp': 'app.services.ftp.FTPService',
        'database': 'app.services.database.DatabaseService',
        'mediainfo': 'app.services.mediainfo.MediaInfoService',
    }
    
    @classmethod
    def create_service(cls, service_type: str) -> BaseService:
        """
        Create a service instance of the specified type.
        
        Args:
            service_type: Type of service to create
            
        Returns:
            Service instance
            
        Raises:
            ValueError: If service type is not supported
            ImportError: If service module cannot be imported
        """
        if service_type not in cls.SERVICE_MAPPINGS:
            raise ValueError(f"Unsupported service type: {service_type}")
        
        module_path = cls.SERVICE_MAPPINGS[service_type]
        module_name, class_name = module_path.rsplit('.', 1)
        
        try:
            # Import the module
            module = importlib.import_module(module_name)
            
            # Get the service class
            service_class = getattr(module, class_name)
            
            # Create and return service instance
            return service_class()
            
        except ImportError as e:
            raise ImportError(f"Could not import service module {module_name}: {e}")
        except AttributeError as e:
            raise AttributeError(f"Service class {class_name} not found in {module_name}: {e}")
        except Exception as e:
            raise Exception(f"Error creating service {service_type}: {e}")
    
    @classmethod
    def get_supported_services(cls) -> list:
        """Get list of supported service types"""
        return list(cls.SERVICE_MAPPINGS.keys())
    
    @classmethod
    def is_service_supported(cls, service_type: str) -> bool:
        """Check if a service type is supported"""
        return service_type in cls.SERVICE_MAPPINGS


