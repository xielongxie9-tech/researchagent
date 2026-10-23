from pydantic import BaseModel


# 定义research_memory的长期记忆
class ResearchMemory(BaseModel):
    claim: str
    evidence: str
    source_title: str
    source_url: str
    source_type: str
    confidence: float
    topic: str

from pydantic import BaseModel, Field



class ResearchGap(BaseModel):
    """
    Planner进行Retriever的结果
    """
    topic :str
    response :str
    priority :str

class ResearchQuery(BaseModel):
    """
    Planner 输出
    """

    research_brief: str = Field(
        description="详细的科研研究计划"
    )
    research_gaps: list[ResearchGap]= Field(description="planner根据retriever的结果对于researcher研究主题进行跳过相关的说明")


class ResearchTask(BaseModel):
    """
    单个研究任务
    """

    research_topic: str = Field(
        description="需要研究的具体主题"
    )


class ResearchTaskPlan(BaseModel):
    """
    Supervisor 输出的研究任务列表
    """

    tasks: list[ResearchTask] = Field(
        description="需要并行执行的研究任务，最多3个"
    )


class ResearchReviewer(BaseModel):
    """
    Reviewer 输出
    """

    passed: bool = Field(
        description="当前研究结果是否足够"
    )

    review_result: str = Field(
        description="详细评价以及缺失的信息"
    )

class ResearchEvidence(BaseModel):
    """
    单条科研证据
    """
    research_id: str = Field(description="搜索的id")

    evidence_id : str = Field(description="证据的id")
    
    claim: str = Field(
        description="基于资料得到的核心研究结论"
    )

    evidence: str = Field(
        description="支持该结论的具体证据"
    )

    source_title: str = Field(
        description="证据来源标题"
    )

    source_url: str = Field(
        description="必须来自原始的搜索结果，不允许自己猜测URL"
    )

    source_type: str = Field(
        description="来源类型，例如 paper、webpage、documentation"
    )

    relevance_score: float = Field(
        ge=0,
        le=1,
        description="来源与当前研究任务的相关性，0到1"
    )

    source_authority : float = Field(description="""判断evidence来源(source_url)的可信度，其中
    paper : 0.95,
    official_documentation : 0.95,
    official_website : 0.90,
    news: 0.75,
    blog: 0.60,
    forum: 0.40
    """)
    confidence: float = Field(
        ge=0,
        le=1,
        description="当前研究结论的可信度，其值应该是当前evidence的relevance_score * source_authority"
    )


class ResearchEvidenceCollection(BaseModel):
    """
    Researcher 输出的证据集合
    """

    evidences: list[ResearchEvidence] = Field(
        description="当前研究任务得到的科研证据"
    )

# 对researcher的结果实现聚合，冲突消解，去重相关的schema
class EvidenceConflict(BaseModel):
    """
    两条或者多条Evidence之间的冲突
    """
    topic : str = Field(description="产生冲突的研究主题")
    claims : list[str] = Field(description="存在冲突的不同结论")
    explanation : str = Field(description="为什么这些结论存在冲突")
    resolution : str = Field(description="对冲突的处理方式")

class  SynthesizedEvidence(BaseModel):
    """
        synthesizer整合后的Evidence
    """
    claim : str = Field(description="最终保留的结论")
    support_evidence : str = Field(description="支持该结论的证据")
    source_urls : list[str] = Field(description="支持该结论的所有的来源url")
    source_title : list[str] = Field(description="支持该结论的所有的来源的标题")
    confidence : float =Field(ge=0 ,le=1 ,description="综合可信度")
    is_conflicted : bool = Field(description="支持该结论的来源是否存在冲突")

class SynthesisResult(BaseModel):
    """
    Synthesizer的最终输出结果
    """
    evidences : list[SynthesizedEvidence]
    conflicts : list[EvidenceConflict]


# 定义research_memory的长期记忆
class ResearchMemory(BaseModel):
    claim: str
    evidence: str
    source_title: str
    source_url: str
    source_type: str
    confidence: float
    topic: str

# 证据列表
class ResearchEvidenceList(BaseModel):
    """
    ResearchEvidence的列表
    """
    evidences : list[ResearchEvidence] = Field(description="当前研究任务得到的科研证据")

# citation mapping
class Citation(BaseModel):
    citation_id : int
    evidence_id : str
    claim : str
