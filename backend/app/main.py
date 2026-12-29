from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from app.agent import run_agent
from sqlalchemy.orm import Session
from fastapi import Depends
from app.database import get_db
from app.models import CodeChangeProposal, Project
from app.schemas import CodeChangeDecisionRequest, CodeChangeProposalCreate, CodeChangeProposalResponse,AgentProposalRequest
from app.database import engine
from app.mcp_client import get_mcp_tools, call_mcp_tool
from app.routers.projects import router as projects_router
from app.routers.tasks import router as tasks_router
from app.schemas import MCPToolExecuteRequest,AgentChatRequest, AgentChatResponse
from app.tool_permissions import ALLOWED_MCP_TOOLS
from app.proposal_service import create_proposal
import os
from app.groq_client import ask_groq
app = FastAPI(
    title="MCP Engineering Workspace",
    version="0.1.0",
)



app.include_router(projects_router)
app.include_router(tasks_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "backend",
    }


@app.get("/health/db")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        )


@app.get("/mcp/tools")
async def list_mcp_tools():
    tools = await get_mcp_tools()

    return {
        "count": len(tools),
        "tools": tools,
    }


@app.post("/mcp/execute")
async def execute_mcp_tool(request: MCPToolExecuteRequest):
    if request.tool_name not in ALLOWED_MCP_TOOLS:
        raise HTTPException(
            status_code=400,
            detail=f"Tool '{request.tool_name}' is not allowed",
        )

    try:
        result = await call_mcp_tool(
            request.tool_name,
            request.arguments,
        )
        return result

    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"MCP tool execution failed: {str(e)}",
        ) from e

@app.post("/agent/chat", response_model=AgentChatResponse)
async def chat_with_agent(
    request: AgentChatRequest,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(
        Project.id == request.project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    if not project.workspace_path:
        raise HTTPException(
            status_code=400,
            detail="This project does not have a connected GitHub repository.",
        )

    try:
        result = await run_agent(
            request.message,
            request.project_id,
        )
        return AgentChatResponse(**result)

    except Exception as exc:
        print("AI AGENT ERROR:", repr(exc))
        raise HTTPException(
            status_code=502,
            detail="AI agent request failed. Check the backend logs.",
        ) from exc
    
@app.post("/proposals/{proposal_id}/decision")
async def decide_code_change(
    proposal_id: int,
    request: CodeChangeDecisionRequest,
    db: Session = Depends(get_db),
):
    proposal = db.query(CodeChangeProposal).filter(
        CodeChangeProposal.id == proposal_id
    ).first()

    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    if proposal.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This proposal has already been processed.",
        )

    if request.decision == "reject":
        proposal.status = "rejected"
        db.commit()
        return {
            "success": True,
            "message": "Proposal rejected. No files were changed.",
        }

    if proposal.project_id is None:
        raise HTTPException(
            status_code=409,
            detail="This legacy proposal is not associated with a project and cannot be safely applied.",
        )

    project = db.query(Project).filter(
        Project.id == proposal.project_id
    ).first()

    if not project or not project.workspace_path:
        raise HTTPException(
            status_code=404,
            detail="The proposal's project workspace was not found.",
        )
    approval_token = os.getenv("MCP_APPROVAL_TOKEN")

    if not approval_token:
        raise HTTPException(
            status_code=500,
            detail="Approval token is not configured.",
        )

    result = await call_mcp_tool(
        "apply_change_with_approval",
        {
            "project_id": proposal.project_id,
            "file_path": proposal.file_path,
            "proposed_content": proposal.proposed_content,
            "expected_hash": proposal.original_hash,
            "approval_token": approval_token,
        },
    )

    if result.get("is_error"):
        raise HTTPException(status_code=500, detail="Failed to apply approved change")

    import json

    content = result.get("content", [])
    if not content:
        raise HTTPException(status_code=500, detail="Empty response from MCP server")

    try:
        apply_result = json.loads(content[0]["text"])
    except (json.JSONDecodeError, KeyError, TypeError):
        raise HTTPException(status_code=500, detail="Invalid response from MCP server")

    if not apply_result.get("success"):
        raise HTTPException(status_code=409, detail=apply_result.get("message"))

    proposal.status = "applied"
    db.commit()

    return apply_result

@app.post("/proposals", response_model=CodeChangeProposalResponse)
async def create_code_change_proposal(
    request: CodeChangeProposalCreate,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(
        Project.id == request.project_id
    ).first()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    if not project.workspace_path:
        raise HTTPException(
            status_code=400,
            detail="This project does not have a connected GitHub repository.",
        )

    result = await call_mcp_tool(
        "read_file_for_proposal",
        {
            "project_id": request.project_id,
            "file_path": request.file_path,
        },
    )

    if result.get("is_error"):
        raise HTTPException(status_code=400, detail="Could not read the project file.")

    content = result.get("content", [])

    if not content:
        raise HTTPException(status_code=400, detail="File content is empty.")

    original_content = content[0]["text"]

    proposal = create_proposal(
        db=db,
        project_id=request.project_id,
        file_path=request.file_path,
        original_content=original_content,
        proposed_content=request.proposed_content,
    )

    return proposal


@app.get(
    "/projects/{project_id}/proposals",
    response_model=list[CodeChangeProposalResponse],
)
def get_project_proposals(
    project_id: int,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found.",
        )

    proposals = (
        db.query(CodeChangeProposal)
        .filter(CodeChangeProposal.project_id == project_id)
        .order_by(CodeChangeProposal.created_at.desc())
        .all()
    )

    return proposals

@app.get("/proposals/{proposal_id}", response_model=CodeChangeProposalResponse)
def get_code_change_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
):
    proposal = db.query(CodeChangeProposal).filter(
        CodeChangeProposal.id == proposal_id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=404,
            detail="Proposal not found",
        )

    return proposal

@app.delete("/proposals/{proposal_id}")
def delete_code_change_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
):
    proposal = db.query(CodeChangeProposal).filter(
        CodeChangeProposal.id == proposal_id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=404,
            detail="Proposal not found.",
        )

    if proposal.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="Only pending proposals can be deleted.",
        )

    db.delete(proposal)
    db.commit()

    return {
        "success": True,
        "message": "Pending proposal deleted successfully.",
    }

@app.post("/agent/propose-change", response_model=CodeChangeProposalResponse)
async def propose_code_change(
    request: AgentProposalRequest,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(
        Project.id == request.project_id
    ).first()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    if not project.workspace_path:
        raise HTTPException(
            status_code=400,
            detail="This project does not have a connected GitHub repository.",
        )

    result = await call_mcp_tool(
        "read_file_for_proposal",
        {
            "project_id": request.project_id,
            "file_path": request.file_path,
        },
    )

    if result.get("is_error"):
        raise HTTPException(status_code=400, detail="Could not read the project file.")

    content = result.get("content", [])

    if not content or not isinstance(content[0], dict):
        raise HTTPException(status_code=400, detail="File content is empty.")

    original_content = content[0].get("text")

    if not isinstance(original_content, str):
        raise HTTPException(status_code=400, detail="Invalid file content.")

    prompt = f"""
You are a senior software engineer.
Modify the following file according to the instruction.

File path: {request.file_path}
Instruction: {request.instruction}

Current file content:
{original_content}

Rules:
- Return the complete updated file content.
- Do not use Markdown code fences.
- Do not explain your changes.
- Preserve unrelated functionality.
"""

    proposed_content = ask_groq(prompt)

    if not isinstance(proposed_content, str) or not proposed_content.strip():
        raise HTTPException(
            status_code=500,
            detail="AI could not generate the proposed file content.",
        )

    proposal = create_proposal(
        db=db,
        project_id=request.project_id,
        file_path=request.file_path,
        original_content=original_content,
        proposed_content=proposed_content,
    )

    return proposal