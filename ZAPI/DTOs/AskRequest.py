from pydantic import BaseModel

class AskRequest(BaseModel):
    query: str
    strategy: str
    provider: str