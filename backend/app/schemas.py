from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    repository_url: str | None = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str | None
    repository_url: str | None
    workspace_path: str | None
    owner_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TaskCreate(BaseModel):
    title: str
    description: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    status: str
    project_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)    


class MCPToolExecuteRequest(BaseModel):
    tool_name: str
    arguments: dict = Field(default_factory=dict)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    project_id: int = Field(gt=0)


class AgentChatResponse(BaseModel):
    answer: str
    tools_used: list[str] = Field(default_factory=list)


class CodeChangeProposalResponse(BaseModel):
    id: int
    project_id: int | None
    file_path: str
    original_content: str
    proposed_content: str
    status: str
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CodeChangeDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve|reject)$")

class CodeChangeProposalCreate(BaseModel):
    project_id: int = Field(gt=0)
    file_path: str = Field(min_length=1, max_length=1000)
    proposed_content: str

class AgentProposalRequest(BaseModel):
    project_id: int = Field(gt=0)    
    file_path: str = Field(min_length=1, max_length=1000)
    instruction: str = Field(min_length=1)
