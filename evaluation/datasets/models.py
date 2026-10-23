from datetime import datetime

from pydantic import BaseModel


class Evidence(BaseModel):
    """
    research 阶段产生的证据
    """
    id : str
    # evidence : str
    title : str
    url : str
    content : str
    source : str
    created_at : datetime
    retrieval_score : float = 0.0
    rerank_score : float = 0.0
    retrieval_source : str = "unknown"