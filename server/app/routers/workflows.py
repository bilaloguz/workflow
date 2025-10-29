from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..deps import get_db, require_admin
from ..schemas import (
    WorkflowCreate, WorkflowUpdate, WorkflowOut,
    WorkflowNodeCreate, WorkflowNodeUpdate, WorkflowNodeOut,
)
from ..crud_workflows import (
    list_workflows, get_workflow, create_workflow, update_workflow, delete_workflow,
    list_nodes, create_node, update_node, get_node, delete_node, delete_nodes_for_workflow,
)
from ..workflow_engine import execute_workflow


router = APIRouter(prefix="/workflows", tags=["workflows"], dependencies=[Depends(require_admin)])


@router.get("", response_model=List[WorkflowOut])
def list_workflows_route(db: Session = Depends(get_db)):
    return list_workflows(db)


@router.post("", response_model=WorkflowOut)
def create_workflow_route(payload: WorkflowCreate, db: Session = Depends(get_db)):
    return create_workflow(db, name=payload.name, path=payload.path, config=payload.config)


@router.get("/{workflow_id}", response_model=WorkflowOut)
def get_workflow_route(workflow_id: int, db: Session = Depends(get_db)):
    w = get_workflow(db, workflow_id)
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return w


@router.put("/{workflow_id}", response_model=WorkflowOut)
def update_workflow_route(workflow_id: int, payload: WorkflowUpdate, db: Session = Depends(get_db)):
    w = get_workflow(db, workflow_id)
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return update_workflow(db, w, name=payload.name, path=payload.path, config=payload.config)


@router.delete("/{workflow_id}", status_code=204)
def delete_workflow_route(workflow_id: int, db: Session = Depends(get_db)):
    w = get_workflow(db, workflow_id)
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
    delete_workflow(db, w)
    return None


@router.post("/{workflow_id}/run")
async def run_workflow_route(workflow_id: int, payload: dict | None = None):
    input_data = payload or {}
    exec_id = await execute_workflow(workflow_id, input_data, verbose=bool(input_data.get('verbose', False)))
    return {"execution_id": exec_id}


@router.get("/{workflow_id}/nodes", response_model=List[WorkflowNodeOut])
def list_nodes_route(workflow_id: int, db: Session = Depends(get_db)):
    return list_nodes(db, workflow_id)


@router.delete("/{workflow_id}/nodes", status_code=204)
def delete_nodes_for_workflow_route(workflow_id: int, db: Session = Depends(get_db)):
    delete_nodes_for_workflow(db, workflow_id)
    return None


@router.post("/{workflow_id}/nodes", response_model=WorkflowNodeOut)
def create_node_route(workflow_id: int, payload: WorkflowNodeCreate, db: Session = Depends(get_db)):
    return create_node(db, workflow_id=workflow_id, name=payload.name, service_type=payload.service_type, on_success_node_id=payload.on_success_node_id, on_failure_node_id=payload.on_failure_node_id)


@router.put("/nodes/{node_id}", response_model=WorkflowNodeOut)
def update_node_route(node_id: int, payload: WorkflowNodeUpdate, db: Session = Depends(get_db)):
    n = get_node(db, node_id)
    if not n:
        raise HTTPException(status_code=404, detail="Node not found")
    return update_node(db, n, name=payload.name, service_type=payload.service_type, on_success_node_id=payload.on_success_node_id, on_failure_node_id=payload.on_failure_node_id)


@router.delete("/nodes/{node_id}", status_code=204)
def delete_node_route(node_id: int, db: Session = Depends(get_db)):
    n = get_node(db, node_id)
    if not n:
        raise HTTPException(status_code=404, detail="Node not found")
    delete_node(db, n)
    return None


