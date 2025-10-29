from sqlalchemy import Column, Integer, String, UniqueConstraint, ForeignKey, JSON, DateTime, Text, Boolean
from sqlalchemy.orm import Mapped, mapped_column
import enum
from datetime import datetime
from .db import Base


class Role(str, enum.Enum):
	user = "user"
	admin = "admin"


class User(Base):
	__tablename__ = "users"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
	username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
	email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
	password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
	role: Mapped[Role] = mapped_column(String, nullable=False, default=Role.user)

	__table_args__ = (
		UniqueConstraint("username", name="uq_users_username"),
		UniqueConstraint("email", name="uq_users_email"),
	)


class ServiceType(str, enum.Enum):
    thumbnail = "thumbnail"
    transfer = "transfer"
    low_res = "low_res"
    ftp = "ftp"
    converter = "converter"
    watcher = "watcher"
    database = "database"
    mediainfo = "mediainfo"


class LogLevel(str, enum.Enum):
    """Log levels for structured logging"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class Log(Base):
    """Database model for storing workflow execution logs"""
    __tablename__ = "logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    execution_id: Mapped[str] = mapped_column(String(100), index=True, nullable=True)
    workflow_id: Mapped[int] = mapped_column(Integer, index=True, nullable=True)
    node_id: Mapped[int] = mapped_column(Integer, index=True, nullable=True)
    service_type: Mapped[str] = mapped_column(String(50), nullable=True)
    level: Mapped[LogLevel] = mapped_column(String, nullable=False, default=LogLevel.INFO)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    
    # Index for efficient querying
    __table_args__ = (
        UniqueConstraint("timestamp", "execution_id", "node_id", name="uq_log_entry"),
    )


class Workflow(Base):
	__tablename__ = "workflows"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
	name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
	path: Mapped[str] = mapped_column(String(512), nullable=False)
	config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class WorkflowNode(Base):
	__tablename__ = "workflow_nodes"
	id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
	workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id", ondelete="CASCADE"), index=True, nullable=False)
	name: Mapped[str] = mapped_column(String(100), nullable=False)
	service_type: Mapped[ServiceType] = mapped_column(String, nullable=False)
	on_success_node_id: Mapped[int | None] = mapped_column(ForeignKey("workflow_nodes.id", ondelete="SET NULL"), nullable=True)
	on_failure_node_id: Mapped[int | None] = mapped_column(ForeignKey("workflow_nodes.id", ondelete="SET NULL"), nullable=True)
	# New: per-node configuration/settings (e.g., max_retries)
	config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class TriggerType(str, enum.Enum):
    schedule = "schedule"
    user = "user"
    fs = "fs"


class Trigger(Base):
    __tablename__ = "triggers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    workflow_id: Mapped[int] = mapped_column(ForeignKey("workflows.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[TriggerType] = mapped_column(String, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    last_fired_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)



