
import json

from app.groq_client import client
from app.mcp_client import call_mcp_tool
from app.tool_permissions import ALLOWED_MCP_TOOLS

MODEL = "openai/gpt-oss-20b"

SYSTEM_PROMPT = """
You are an AI engineering assistant connected to a project through MCP.

General rules:
1. Use only the registered MCP tools provided to you.
2. Never invent tool names or function calls.
3. The exact registered tool names are:
   - ping
   - list_project_files
   - read_project_file
   - analyze_project_structure
   - git_status
4. When calling a tool, use its exact registered name, character for character.
5. Never insert spaces, change capitalization, or rename a tool.
6. Never claim to have read a file unless read_project_file executed successfully.
7. Use actual MCP tool results when answering project-related questions.
8. Never invent code, filenames, line numbers, or tool results.
9. If a tool fails, clearly explain the failure.
10. After receiving tool results, respond in normal readable text.

Code review rules:
1. Read the actual source files using read_project_file before reviewing them.
2. Review for bugs, security vulnerabilities, inefficient logic, and code quality.
3. Every finding must include:
   - Severity: Critical, High, Medium, or Low.
   - Exact file path.
   - Exact line number from the numbered source.
   - A short code snippet as evidence.
   - Explanation of the problem.
   - Suggested fix.
4. Line numbers must match the MCP tool output exactly.
5. Do not report hypothetical issues as confirmed findings.
6. If you cannot verify a finding from the source, label it as a potential concern.
7. Do not invent line numbers. If exact evidence is unavailable, say so.
8. If no issues are found, clearly state that.
9. Do not modify files during a code review.

"""

MCP_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "ping",
            "description": "Check whether the MCP server is responding.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_project_files",
            "description": "List files available in the connected project.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_project_file",
            "description": "Read a permitted text file from the project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Relative path of the file to read.",
                    }
                },
                "required": ["file_path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_project_structure",
            "description": "Analyze the project's directory and file structure.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "git_status",
            "description": "Check the project's current Git branch and changes.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]



async def run_agent(message: str,project_id: int) -> dict:
    """Run an AI agent that can execute multiple rounds of approved MCP tools."""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message},
    ]

    tools_used = []
    max_tool_rounds = 5

    for _ in range(max_tool_rounds):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=MCP_TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0,
            max_tokens=4000,
        )

        assistant_message = response.choices[0].message

        # No more tool calls: return the final answer.
        if not assistant_message.tool_calls:
            return {
                "answer": assistant_message.content or "I couldn't generate a response.",
                "tools_used": list(dict.fromkeys(tools_used)),
            }

        # Preserve the assistant's tool-call message.
        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        # Execute every requested tool.
        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name

            if tool_name not in ALLOWED_MCP_TOOLS:
                tool_result = {
                    "error": "Tool is not approved for execution."
                }
            else:
                try:
                    arguments = json.loads(
                        tool_call.function.arguments or "{}"
                    )
                    if tool_name != "ping":
                        arguments["project_id"] = project_id

                    result = await call_mcp_tool(tool_name, arguments)
                    tool_result = result

                    tools_used.append(tool_name)

                except (json.JSONDecodeError, TypeError, ValueError):
                    tool_result = {
                        "error": "Invalid tool arguments."
                    }
                except Exception as exc:
                    print(f"MCP TOOL ERROR ({tool_name}):", repr(exc))
                    tool_result = {
                        "error": "Tool execution failed."
                    }

            # Return the tool result to the model.
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_result, default=str),
            })

    return {
        "answer": (
            "I reached the maximum number of tool-execution rounds. "
            "Please narrow your request and try again."
        ),
        "tools_used": list(dict.fromkeys(tools_used)),
    }
