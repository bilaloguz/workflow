from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal, Dict, Any


RoleLiteral = Literal["user", "admin"]


class UserBase(BaseModel):
	username: str = Field(min_length=3, max_length=50)
	email: EmailStr
	role: RoleLiteral = "user"


class UserCreate(UserBase):
	password: str = Field(min_length=6, max_length=128)


class UserUpdate(BaseModel):
	username: Optional[str] = Field(default=None, min_length=3, max_length=50)
	email: Optional[EmailStr] = None
	role: Optional[RoleLiteral] = None
	password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class UserOut(BaseModel):
	id: int
	username: str
	email: EmailStr
	role: RoleLiteral

	class Config:
		from_attributes = True


class Token(BaseModel):
	access_token: str
	token_type: str = "bearer"


class TokenPayload(BaseModel):
	sub: str


ServiceTypeLiteral = Literal['thumbnail', 'transfer', 'low_res', 'ftp', 'converter', 'watcher', 'database', 'mediainfo']


class WorkflowBase(BaseModel):
	name: str
	path: str
	config: Dict[str, Any] = {}


class WorkflowCreate(WorkflowBase):
	pass


class WorkflowUpdate(BaseModel):
	name: Optional[str] = None
	path: Optional[str] = None
	config: Optional[Dict[str, Any]] = None


class WorkflowOut(WorkflowBase):
	id: int

	class Config:
		from_attributes = True


class WorkflowNodeBase(BaseModel):
	name: str
	service_type: ServiceTypeLiteral
	on_success_node_id: Optional[int] = None
	on_failure_node_id: Optional[int] = None


class WorkflowNodeCreate(WorkflowNodeBase):
	workflow_id: int


class WorkflowNodeUpdate(BaseModel):
	name: Optional[str] = None
	service_type: Optional[ServiceTypeLiteral] = None
	on_success_node_id: Optional[int] = None
	on_failure_node_id: Optional[int] = None


class WorkflowNodeOut(WorkflowNodeBase):
	id: int
	workflow_id: int

	class Config:
		from_attributes = True


# Triggers
TriggerTypeLiteral = Literal['schedule', 'user', 'fs']


class TriggerBase(BaseModel):
    name: str
    type: TriggerTypeLiteral
    enabled: bool = True
    config: Dict[str, Any] = {}


class TriggerCreate(TriggerBase):
    workflow_id: int


class TriggerUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[TriggerTypeLiteral] = None
    enabled: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None


class TriggerOut(TriggerBase):
    id: int
    workflow_id: int
    last_fired_at: Optional[str] = None

    class Config:
        from_attributes = True

