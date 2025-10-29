from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..deps import get_db, require_admin
from ..models import Trigger, Workflow, TriggerType, WorkflowNode
from ..schemas import TriggerCreate, TriggerUpdate, TriggerOut

router = APIRouter(prefix="/triggers", tags=["triggers"], dependencies=[Depends(require_admin)])


def _first_node_is_watcher(db: Session, workflow_id: int) -> bool:
    nodes = db.query(WorkflowNode).filter(WorkflowNode.workflow_id == workflow_id).all()
    if not nodes:
        return False
    # start node = no incoming edges
    has_incoming = {n.id: False for n in nodes}
    for n in nodes:
        if n.on_success_node_id:
            has_incoming[n.on_success_node_id] = True
        if n.on_failure_node_id:
            has_incoming[n.on_failure_node_id] = True
    start = next((n for n in nodes if not has_incoming.get(n.id, False)), None)
    return bool(start and str(start.service_type) == 'watcher')


@router.get("", response_model=List[TriggerOut])
def list_triggers(workflow_id: int | None = None, db: Session = Depends(get_db)):
    q = db.query(Trigger)
    if workflow_id is not None:
        q = q.filter(Trigger.workflow_id == workflow_id)
    return q.all()


@router.post("", response_model=TriggerOut)
def create_trigger(payload: TriggerCreate, db: Session = Depends(get_db)):
    w = db.query(Workflow).filter(Workflow.id == payload.workflow_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if payload.type == 'fs' and not _first_node_is_watcher(db, payload.workflow_id):
        raise HTTPException(status_code=400, detail="Filesystem trigger requires 'watcher' as first node")
    # Upsert: A workflow can only have ONE trigger. If exists, update it.
    existing = db.query(Trigger).filter(Trigger.workflow_id == payload.workflow_id).first()
    if existing:
        existing.name = payload.name
        existing.type = TriggerType(payload.type)
        existing.enabled = payload.enabled
        existing.config = payload.config or {}
        db.commit()
        db.refresh(existing)
        return existing
    else:
        t = Trigger(
            workflow_id=payload.workflow_id,
            name=payload.name,
            type=TriggerType(payload.type),
            enabled=payload.enabled,
            config=payload.config or {},
        )
        db.add(t)
        db.commit()
        db.refresh(t)
        return t


@router.put("/{trigger_id}", response_model=TriggerOut)
def update_trigger(trigger_id: int, payload: TriggerUpdate, db: Session = Depends(get_db)):
    t = db.query(Trigger).filter(Trigger.id == trigger_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trigger not found")
    if payload.name is not None:
        t.name = payload.name
    if payload.type is not None:
        if payload.type == 'fs' and not _first_node_is_watcher(db, t.workflow_id):
            raise HTTPException(status_code=400, detail="Filesystem trigger requires 'watcher' as first node")
        t.type = TriggerType(payload.type)
    if payload.enabled is not None:
        t.enabled = payload.enabled
    if payload.config is not None:
        t.config = payload.config
    db.commit()
    db.refresh(t)
    return t


@router.delete("/{trigger_id}", status_code=204)
def delete_trigger(trigger_id: int, db: Session = Depends(get_db)):
    t = db.query(Trigger).filter(Trigger.id == trigger_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Trigger not found")
    db.delete(t)
    db.commit()
    return None


