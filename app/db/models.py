from datetime import datetime,timezone

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from sqlalchemy import (
    DateTime,
    Integer,
    String,
    Text, func, Float, UniqueConstraint,
)

# 使用ORM将表中的每一条记录映射为一个实例对象

# 所有模型类的统一基类
class Base(DeclarativeBase):
    pass

# 定义研究任务执行表类
class ResearchRecord(Base):
    __tablename__ = "research_records"

    id : Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    research_id : Mapped[str] = mapped_column(
        String(64),
        unique=True,
        index=True,
        nullable=False,
    )
    query : Mapped[str] = mapped_column(
        Text,
        nullable=True,
    )
    max_iterations : Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3,
    )
    status : Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="PENDING",
    )
    answer : Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    error : Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    error_code : Mapped[str | None] = mapped_column(
        String(64),
        nullable = True,
    )
    failed_node : Mapped[str | None] = mapped_column(
        String(64),
        nullable = True,
    )
    failed_tool : Mapped[str | None] = mapped_column(
        String(64),
        nullable = True,
    )
    retry_count : Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    created_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at : Mapped[datetime] = mapped_column(
        DateTime(timezone=True), #显示声明支持时区
        server_default=func.now(),
        onupdate=func.now(),
    )

class AgentTrace(Base):
    __tablename__ = "agent_traces"
    id : Mapped[int] = mapped_column(
        Integer,primary_key=True,
        autoincrement=True,
    )
    research_id : Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    traces_type : Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    node_name: Mapped[str] = mapped_column(
        String(64),
        nullable=True,
    )
    tool_name : Mapped[str] = mapped_column(
        String(64),
        nullable=True,
    )
    model_name : Mapped[str] = mapped_column(
        String(64),
        nullable=True,
    )
    started_at : Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )
    finished_at : Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )
    duration_ms : Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    input_tokens : Mapped[int | None] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    output_tokens : Mapped[int | None] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    total_tokens : Mapped[int | None] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    retry_count : Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    status : Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )
    error : Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )



# Evidence
class ResearchEvidence(Base):
    __tablename__ = "research_evidences"
    __table_args__ = (
        UniqueConstraint(
            "research_id",
            "evidence_id",
            name="uq_research_evidence",
        ),
    )
    id : Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    research_id : Mapped[str] = mapped_column(
        String(64),
        index=True,
        nullable=False,
    )
    evidence_id : Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    title : Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )
    content : Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    source : Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )
    url : Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    retrieval_score : Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    created_at : Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

# Citation
class ResearchCitation(Base):
    __tablename__ = "research_citations"
    __table_args__ = (
        UniqueConstraint(
            "research_id",
            "citation_index",
            name="uq_research_citation",
        ),
    )

    id : Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    research_id : Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )
    citation_index : Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    evidence_id : Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )
    claim : Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    supported : Mapped[bool] = mapped_column(
        nullable=False,
        default=False,
    )
    score : Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    reson : Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
