
import { useEffect, useState, type FormEvent } from 'react'
import { sendMessage } from './api/agent'
import {
  getProjects,
  createProject,
  downloadProject,
  type Project,
} from './api/projects'
import './App.css'
import ProposalReview from './components/ProposalReview'

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  tools_used?: string[]
}

function App() {
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [loading, setLoading] = useState(false)

  const [downloadingProject, setDownloadingProject] = useState(false)
  const [downloadError, setDownloadError] = useState('')

  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null)

  const [projectName, setProjectName] = useState('')
  const [repositoryUrl, setRepositoryUrl] = useState('')
  const [creatingProject, setCreatingProject] = useState(false)

  const [projectError, setProjectError] = useState('')

  // Load existing projects when the application starts.
  useEffect(() => {
    async function loadProjects() {
      try {
        const data = await getProjects()

        setProjects(data)

        if (data.length > 0) {
          setSelectedProjectId(data[0].id)
        }
      } catch (error) {
        setProjectError(
          error instanceof Error
            ? error.message
            : 'Failed to load projects.'
        )
      }
    }

    loadProjects()
  }, [])

  // Create a project and connect its GitHub repository.
  async function handleCreateProject(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    if (
      !projectName.trim() ||
      !repositoryUrl.trim() ||
      creatingProject
    ) {
      return
    }

    setCreatingProject(true)
    setProjectError('')

    try {
      const newProject = await createProject({
        name: projectName.trim(),
        repository_url: repositoryUrl.trim(),
      })

      setProjects((previous) => [...previous, newProject])
      setSelectedProjectId(newProject.id)

      setProjectName('')
      setRepositoryUrl('')
      setMessages([])
      setMessage('')
    } catch (error) {
      setProjectError(
        error instanceof Error
          ? error.message
          : 'Failed to create project.'
      )
    } finally {
      setCreatingProject(false)
    }
  }

  // Download the currently selected project as a ZIP file.
  async function handleDownloadProject() {
    if (selectedProjectId === null || downloadingProject) {
      return
    }

    setDownloadingProject(true)
    setDownloadError('')

    try {
      await downloadProject(selectedProjectId)
    } catch (error) {
      setDownloadError(
        error instanceof Error
          ? error.message
          : 'Failed to download project.'
      )
    } finally {
      setDownloadingProject(false)
    }
  }

  // Handle project selection.
  function handleProjectChange(projectId: number | null) {
    setSelectedProjectId(projectId)
    setMessages([])
    setMessage('')
    setProjectError('')
    setDownloadError('')
  }

  // Send messages to the AI agent for the selected project.
  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    const userMessage = message.trim()

    if (!userMessage || loading) return

    if (!selectedProjectId) {
      setProjectError('Please select a project first.')
      return
    }

    setProjectError('')

    setMessages((previous) => [
      ...previous,
      { role: 'user', content: userMessage },
    ])

    setMessage('')
    setLoading(true)

    try {
      const result = await sendMessage(
        userMessage,
        selectedProjectId
      )

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: result.answer,
          tools_used: result.tools_used,
        },
      ])
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content:
            error instanceof Error
              ? error.message
              : 'Something went wrong.',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>MCP Engineering Workspace</h1>
        <p>Your AI-powered engineering assistant</p>
      </header>

      {/* Project management section */}
      <section className="project-panel">
        <h2>Project Workspace</h2>

        <div className="project-selector">
          <label htmlFor="project-select">
            Select Project
          </label>

          <select
            id="project-select"
            value={selectedProjectId ?? ''}
            onChange={(event) =>
              handleProjectChange(
                event.target.value
                  ? Number(event.target.value)
                  : null
              )
            }
          >
            <option value="">Select a project</option>

            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.name}
              </option>
            ))}
          </select>
        </div>

        <form
          className="project-form"
          onSubmit={handleCreateProject}
        >
          <h3>Connect a GitHub Repository</h3>

          <input
            type="text"
            value={projectName}
            onChange={(event) =>
              setProjectName(event.target.value)
            }
            placeholder="Enter project name"
            required
            disabled={creatingProject}
          />

          <input
            type="url"
            value={repositoryUrl}
            onChange={(event) =>
              setRepositoryUrl(event.target.value)
            }
            placeholder="https://github.com/owner/repository"
            required
            disabled={creatingProject}
          />

          <button
            type="submit"
            disabled={
              creatingProject ||
              !projectName.trim() ||
              !repositoryUrl.trim()
            }
          >
            {creatingProject
              ? 'Connecting Repository...'
              : 'Add Project'}
          </button>
        </form>

        {projectError && (
          <p className="project-error">
            {projectError}
          </p>
        )}

        {selectedProjectId !== null && (
          <p className="project-success">
            Connected project ID: {selectedProjectId}
          </p>
        )}

        {/* Download selected project */}
        {selectedProjectId !== null && (
          <button
            type="button"
            onClick={handleDownloadProject}
            disabled={downloadingProject}
          >
            {downloadingProject
              ? 'Preparing Download...'
              : 'Download Project'}
          </button>
        )}

        {downloadError && (
          <p className="project-error">
            {downloadError}
          </p>
        )}
      </section>

      {/* Proposal review for the selected project */}
      <ProposalReview
        key={selectedProjectId ?? 'no-project'}
        projectId={selectedProjectId}
      />

      {/* AI chat section */}
      <section className="chat-container">
        <div className="messages">
          {messages.length === 0 && (
            <div className="welcome">
              <h2>How can I help you?</h2>
              <p>
                Ask me to analyze your project, inspect files,
                or check Git status.
              </p>
            </div>
          )}

          {messages.map((item, index) => (
            <div
              key={index}
              className={`message ${item.role}`}
            >
              <strong>
                {item.role === 'user'
                  ? 'You'
                  : 'AI Assistant'}
              </strong>

              <p>{item.content}</p>

              {item.tools_used &&
                item.tools_used.length > 0 && (
                  <div className="tools-used">
                    Tools executed: {item.tools_used.join(', ')}
                  </div>
                )}
            </div>
          ))}

          {loading && (
            <div className="loading">
              AI is thinking and analyzing...
            </div>
          )}
        </div>

        <form
          className="chat-form"
          onSubmit={handleSubmit}
        >
          <input
            type="text"
            value={message}
            onChange={(event) =>
              setMessage(event.target.value)
            }
            placeholder={
              selectedProjectId
                ? 'Ask your AI engineering assistant...'
                : 'Select a project first...'
            }
            disabled={loading || selectedProjectId === null}
          />

          <button
            type="submit"
            disabled={
              loading ||
              !message.trim() ||
              selectedProjectId === null
            }
          >
            {loading ? 'Thinking...' : 'Send'}
          </button>
        </form>
      </section>
    </main>
  )
}

export default App
