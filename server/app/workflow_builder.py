from typing import Dict, Any, List, Optional
from .models import ServiceType
from .services import ServiceFactory


class WorkflowBuilder:
    """Utility class for building and validating workflow configurations"""
    
    def __init__(self):
        self.nodes: List[Dict[str, Any]] = []
        self.node_counter = 0
    
    def add_node(
        self, 
        name: str, 
        service_type: ServiceType, 
        config: Dict[str, Any],
        on_success: Optional[str] = None,
        on_failure: Optional[str] = None
    ) -> str:
        """Add a node to the workflow"""
        node_id = f"node_{self.node_counter}"
        self.node_counter += 1
        
        node = {
            "id": node_id,
            "name": name,
            "service_type": service_type,
            "config": config,
            "on_success": on_success,
            "on_failure": on_failure
        }
        
        self.nodes.append(node)
        return node_id
    
    def validate_workflow(self) -> List[str]:
        """Validate the workflow configuration and return list of errors"""
        errors = []
        
        if not self.nodes:
            errors.append("Workflow must have at least one node")
            return errors
        
        # Check for orphaned nodes (nodes that are never reached)
        referenced_nodes = set()
        for node in self.nodes:
            if node.get("on_success"):
                referenced_nodes.add(node["on_success"])
            if node.get("on_failure"):
                referenced_nodes.add(node["on_failure"])
        
        # Find start nodes (nodes with no incoming edges)
        start_nodes = [node for node in self.nodes if node["id"] not in referenced_nodes]
        if not start_nodes:
            errors.append("No start node found (workflow has no entry point)")
        elif len(start_nodes) > 1:
            errors.append(f"Multiple start nodes found: {[n['id'] for n in start_nodes]}")
        
        # Check for cycles
        if self._has_cycles():
            errors.append("Workflow contains cycles")
        
        # Validate individual node configurations
        for node in self.nodes:
            node_errors = self._validate_node(node)
            errors.extend(node_errors)
        
        return errors
    
    def _has_cycles(self) -> bool:
        """Check if the workflow has cycles using DFS"""
        visited = set()
        rec_stack = set()
        
        def dfs(node_id: str) -> bool:
            if node_id in rec_stack:
                return True
            if node_id in visited:
                return False
            
            visited.add(node_id)
            rec_stack.add(node_id)
            
            # Find the node
            node = next((n for n in self.nodes if n["id"] == node_id), None)
            if not node:
                rec_stack.remove(node_id)
                return False
            
            # Check successors
            if node.get("on_success") and dfs(node["on_success"]):
                return True
            if node.get("on_failure") and dfs(node["on_failure"]):
                return True
            
            rec_stack.remove(node_id)
            return False
        
        # Check from each node
        for node in self.nodes:
            if node["id"] not in visited:
                if dfs(node["id"]):
                    return True
        
        return False
    
    def _validate_node(self, node: Dict[str, Any]) -> List[str]:
        """Validate a single node configuration"""
        errors = []
        
        # Validate service type
        try:
            service_type = ServiceType(node["service_type"])
        except ValueError:
            errors.append(f"Node {node['id']}: Invalid service type '{node['service_type']}'")
            return errors
        
        # Validate service configuration
        try:
            service = ServiceFactory.create_service(service_type, node.get("config", {}))
            if not service.validate_config():
                errors.append(f"Node {node['id']}: Invalid configuration for {service_type.value} service")
        except Exception as e:
            errors.append(f"Node {node['id']}: Service validation failed: {str(e)}")
        
        # Validate node references
        if node.get("on_success"):
            if not any(n["id"] == node["on_success"] for n in self.nodes):
                errors.append(f"Node {node['id']}: Success node '{node['on_success']}' not found")
        
        if node.get("on_failure"):
            if not any(n["id"] == node["on_failure"] for n in self.nodes):
                errors.append(f"Node {node['id']}: Failure node '{node['on_failure']}' not found")
        
        return errors
    
    def get_workflow_config(self) -> Dict[str, Any]:
        """Get the complete workflow configuration"""
        return {
            "nodes": self.nodes,
            "node_count": len(self.nodes),
            "is_valid": len(self.validate_workflow()) == 0
        }
    
    def build_example_workflows(self) -> Dict[str, Dict[str, Any]]:
        """Build example workflow configurations for common use cases"""
        examples = {}
        
        # Example 1: Video Processing Pipeline
        self.nodes = []
        self.node_counter = 0
        
        # Extract metadata
        mediainfo_node = self.add_node(
            "Extract Metadata",
            ServiceType.mediainfo,
            {"output_format": "json", "verbose": False}
        )
        
        # Generate thumbnail
        thumbnail_node = self.add_node(
            "Generate Thumbnail",
            ServiceType.thumbnail,
            {
                "output_path": "/output/thumbnails/{input_filename}_thumb.jpg",
                "time_offset": "00:00:10",
                "width": 320,
                "height": 240
            },
            on_success="Create Low-Res Version"
        )
        
        # Create low-res version
        lowres_node = self.add_node(
            "Create Low-Res Version",
            ServiceType.low_res,
            {
                "output_path": "/output/lowres/{input_filename}_lowres.mp4",
                "width": 640,
                "height": 480,
                "bitrate": "500k"
            },
            on_success="Convert Format"
        )
        
        # Convert format
        convert_node = self.add_node(
            "Convert Format",
            ServiceType.converter,
            {
                "output_path": "/output/converted/{input_filename}_converted.mp4",
                "output_format": "mp4"
            },
            on_success="Upload to FTP"
        )
        
        # Upload to FTP
        ftp_node = self.add_node(
            "Upload to FTP",
            ServiceType.ftp,
            {
                "host": "ftp.example.com",
                "username": "user",
                "password": "password",
                "remote_path": "/uploads/{input_filename}_processed.mp4"
            }
        )
        
        # Update node references using node IDs
        for node in self.nodes:
            if node["name"] == "Generate Thumbnail":
                node["on_success"] = "node_2"  # Create Low-Res Version
            elif node["name"] == "Create Low-Res Version":
                node["on_success"] = "node_3"  # Convert Format
            elif node["name"] == "Convert Format":
                node["on_success"] = "node_4"  # Upload to FTP
        
        examples["video_processing"] = self.get_workflow_config()
        
        # Example 2: File Monitoring and Processing
        self.nodes = []
        self.node_counter = 0
        
        # Watch directory
        watch_node = self.add_node(
            "Watch Directory",
            ServiceType.watcher,
            {
                "watch_path": "/input/videos",
                "file_patterns": ["*.mp4", "*.avi", "*.mov"]
            },
            on_success="node_1"  # Process New Files
        )
        
        # Process files
        process_node = self.add_node(
            "Process New Files",
            ServiceType.transfer,
            {
                "destination_path": "/processing/{input_filename}"
            },
            on_success="node_2"  # Extract Metadata
        )
        
        # Extract metadata
        meta_node = self.add_node(
            "Extract Metadata",
            ServiceType.mediainfo,
            {"output_format": "json"}
        )
        
        examples["file_monitoring"] = self.get_workflow_config()
        
        # Example 3: Database Operations
        self.nodes = []
        self.node_counter = 0
        
        # Query database
        query_node = self.add_node(
            "Query Files",
            ServiceType.database,
            {
                "db_path": "/data/media.db",
                "operation": "query",
                "query": "SELECT * FROM files WHERE status = 'pending'"
            },
            on_success="node_1"  # Process Results
        )
        
        # Process results
        process_node = self.add_node(
            "Process Results",
            ServiceType.transfer,
            {
                "destination_path": "/output/processed/{input_filename}"
            }
        )
        
        examples["database_operations"] = self.get_workflow_config()
        
        return examples


# Utility functions
def create_video_processing_workflow() -> Dict[str, Any]:
    """Create a video processing workflow configuration"""
    builder = WorkflowBuilder()
    
    # Extract metadata
    mediainfo_node = builder.add_node(
        "Extract Metadata",
        ServiceType.mediainfo,
        {"output_format": "json", "verbose": False}
    )
    
    # Generate thumbnail
    thumbnail_node = builder.add_node(
        "Generate Thumbnail",
        ServiceType.thumbnail,
        {
            "output_path": "/output/thumbnails/{input_filename}_thumb.jpg",
            "time_offset": "00:00:10",
            "width": 320,
            "height": 240
        },
        on_success="Create Low-Res Version"
    )
    
    # Create low-res version
    lowres_node = builder.add_node(
        "Create Low-Res Version",
        ServiceType.low_res,
        {
            "output_path": "/output/lowres/{input_filename}_lowres.mp4",
            "width": 640,
            "height": 480,
            "bitrate": "500k"
        },
        on_success="Convert Format"
    )
    
    # Convert format
    convert_node = builder.add_node(
        "Convert Format",
        ServiceType.converter,
        {
            "output_path": "/output/converted/{input_filename}_converted.mp4",
            "output_format": "mp4"
        },
        on_success="Upload to FTP"
    )
    
    # Upload to FTP
    ftp_node = builder.add_node(
        "Upload to FTP",
        ServiceType.ftp,
        {
            "host": "ftp.example.com",
            "username": "user",
            "password": "password",
            "remote_path": "/uploads/{input_filename}_processed.mp4"
        }
    )
    
    # Update node references using node IDs
    for node in builder.nodes:
        if node["name"] == "Generate Thumbnail":
            node["on_success"] = "node_2"  # Create Low-Res Version
        elif node["name"] == "Create Low-Res Version":
            node["on_success"] = "node_3"  # Convert Format
        elif node["name"] == "Convert Format":
            node["on_success"] = "node_4"  # Upload to FTP
    
    return builder.get_workflow_config()


def validate_workflow_config(config: Dict[str, Any]) -> List[str]:
    """Validate a workflow configuration"""
    builder = WorkflowBuilder()
    builder.nodes = config.get("nodes", [])
    return builder.validate_workflow()


def get_workflow_templates() -> Dict[str, Dict[str, Any]]:
    """Get predefined workflow templates"""
    builder = WorkflowBuilder()
    return builder.build_example_workflows()


def test_workflow_validation():
    """Test workflow validation with a simple example"""
    builder = WorkflowBuilder()
    
    # Create a simple 2-node workflow
    node1 = builder.add_node("Start", ServiceType.mediainfo, {})
    node2 = builder.add_node("End", ServiceType.transfer, {"destination_path": "/tmp/test"})
    
    # Set up the flow
    for node in builder.nodes:
        if node["name"] == "Start":
            node["on_success"] = "node_1"  # End node
    
    config = builder.get_workflow_config()
    errors = validate_workflow_config(config)
    
    return {
        "config": config,
        "errors": errors,
        "is_valid": len(errors) == 0
    }
