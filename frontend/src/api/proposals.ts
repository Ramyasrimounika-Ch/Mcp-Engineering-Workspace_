export interface CodeChangeProposal {
  id: number;
  project_id: number | null;
  file_path: string;
  original_content: string;
  proposed_content: string;
  status: string;
  created_at: string;
}

export async function createCodeChangeProposal(
  projectId: number,
  filePath: string,
  proposedContent: string
): Promise<CodeChangeProposal> {
  const response = await fetch('/api/proposals', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      file_path: filePath,
      proposed_content: proposedContent,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to create proposal.');
  }

  return response.json();
}

export async function decideCodeChangeProposal(
  proposalId: number,
  decision: 'approve' | 'reject'
) {
  const response = await fetch(`/api/proposals/${proposalId}/decision`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to process proposal.');
  }

  return response.json();
}

export async function generateCodeChangeProposal(
  projectId: number,
  filePath: string,
  instruction: string
): Promise<CodeChangeProposal> {
  const response = await fetch('/api/agent/propose-change', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      project_id: projectId,
      file_path: filePath,
      instruction,
    }),
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to generate proposal.');
  }

  return response.json();
}
export async function getProjectProposals(
  projectId: number
): Promise<CodeChangeProposal[]> {
  const response = await fetch(`/api/projects/${projectId}/proposals`);

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to load project proposals.');
  }

  return response.json();
}
export async function deleteCodeChangeProposal(
  proposalId: number
): Promise<{ success: boolean; message: string }> {
  const response = await fetch(`/api/proposals/${proposalId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Failed to delete proposal.');
  }

  return response.json();
}