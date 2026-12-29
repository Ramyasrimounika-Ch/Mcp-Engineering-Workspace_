
export interface AgentChatRequest {
  message: string
  project_id: number
}

export interface AgentChatResponse {
  answer: string
  tools_used: string[]
}

export async function sendMessage(
  message: string,
  projectId: number
): Promise<AgentChatResponse> {
  const response = await fetch('/api/agent/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message,
      project_id: projectId,
    }),
  })

  if (!response.ok) {
    const errorData = await response.json()
    throw new Error(errorData.detail || 'Failed to communicate with AI agent')
  }

  return response.json()
}
