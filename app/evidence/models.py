from datetime import datetime

from pydantic import BaseModel


class Evidence(BaseModel):
    """
    Research阶段产生的证据
    """

    id : str

    title : str

    content : str

    source : str

    url : str

    created_at : datetime

    retrieval_score : float = 0.0