
export interface Project {
  id: number
  name: string
  description: string | null
  repository_url: string | null
  workspace_path: string | null
  owner_id: number
  created_at: string
}

export interface CreateProjectRequest {
  name: string
  description?: string
  repository_url: string
}

export async function getProjects(): Promise<Project[]> {
  const response = await fetch('/api/projects/')

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail || 'Failed to fetch projects')
  }

  return response.json()
}

export async function createProject(
  project: CreateProjectRequest
): Promise<Project> {
  const response = await fetch('/api/projects/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(project),
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail || 'Failed to create project')
  }

  return response.json()
}

export async function downloadProject(projectId: number): Promise<void> {
  const response = await fetch(
    `/api/projects/${projectId}/download`
  )

  if (!response.ok) {
    let message = 'Failed to download project.'

    try {
      const error = await response.json()
      message = error.detail || message
    } catch {
      // Keep the default error message.
    }

    throw new Error(message)
  }

  const blob = await response.blob()
  const downloadUrl = window.URL.createObjectURL(blob)

  const link = document.createElement('a')
  link.href = downloadUrl
  link.download = `project_${projectId}.zip`

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.URL.revokeObjectURL(downloadUrl)
}