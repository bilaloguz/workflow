from typing import List, Optional
from sqlalchemy.orm import Session
from .models import Workflow, WorkflowNode, ServiceType


def list_workflows(db: Session) -> List[Workflow]:
	return db.query(Workflow).all()


def get_workflow(db: Session, workflow_id: int) -> Optional[Workflow]:
	return db.query(Workflow).filter(Workflow.id == workflow_id).first()


def create_workflow(db: Session, *, name: str, path: str, config: dict) -> Workflow:
	w = Workflow(name=name, path=path, config=config or {})
	db.add(w)
	db.commit()
	db.refresh(w)
	return w


def update_workflow(db: Session, w: Workflow, *, name: Optional[str], path: Optional[str], config: Optional[dict]) -> Workflow:
	if name is not None:
		w.name = name
	if path is not None:
		w.path = path
	if config is not None:
		w.config = config
	db.commit()
	db.refresh(w)
	return w


def delete_workflow(db: Session, w: Workflow) -> None:
	db.delete(w)
	db.commit()


def list_nodes(db: Session, workflow_id: int) -> List[WorkflowNode]:
	return db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id).all()


def delete_nodes_for_workflow(db: Session, workflow_id: int) -> int:
	q = db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id)
	count = q.count()
	q.delete(synchronize_session=False)
	db.commit()
	return count


def create_node(db: Session, *, workflow_id: int, name: str, service_type: str, on_success_node_id: Optional[int], on_failure_node_id: Optional[int]) -> WorkflowNode:
	n = WorkflowNode(
		workflow_id=workflow_id,
		name=name,
		service_type=ServiceType(service_type),
		on_success_node_id=on_success_node_id,
		on_failure_node_id=on_failure_node_id,
	)
	db.add(n)
	db.commit()
	db.refresh(n)
	return n


def update_node(db: Session, n: WorkflowNode, *, name: Optional[str], service_type: Optional[str], on_success_node_id: Optional[int], on_failure_node_id: Optional[int]) -> WorkflowNode:
	if name is not None:
		n.name = name
	if service_type is not None:
		n.service_type = ServiceType(service_type)
	if on_success_node_id is not None:
		n.on_success_node_id = on_success_node_id
	if on_failure_node_id is not None:
		n.on_failure_node_id = on_failure_node_id
	db.commit()
	db.refresh(n)
	return n


def get_node(db: Session, node_id: int) -> Optional[WorkflowNode]:
	return db.query(WorkflowNode).filter(WorkflowNode.id == node_id).first()


def get_workflow_nodes(db: Session, workflow_id: int) -> List[WorkflowNode]:
	"""Get all nodes for a specific workflow"""
	return db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id).all()


def delete_node(db: Session, n: WorkflowNode) -> None:
	db.delete(n)
	db.commit()


