from pydantic import BaseModel, Field



class CitationVerification(BaseModel):
    supported : bool = Field(description="Weather the evidence directly supports the claims")
    sore : float = Field(ge=0.0, le=10.0, description="How strange the evidence supports the claims ,from 0 to 10")
    reson : str = Field(description= "Concise explanation of why the "
            "evidence supports or does not "
            "support the claim.")