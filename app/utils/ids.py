from uuid import uuid4

def create_research_id() ->str:
    return f"research_{uuid4().hex[:12]}"
