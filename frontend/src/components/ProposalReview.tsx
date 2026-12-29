
import { useEffect, useState } from 'react';
import {
  createCodeChangeProposal,
  decideCodeChangeProposal,
  generateCodeChangeProposal,
  getProjectProposals,
  deleteCodeChangeProposal,
  type CodeChangeProposal,
} from '../api/proposals';
import './ProposalReview.css';
import { diffLines } from 'diff';
interface ProposalReviewProps {
  projectId: number | null;
}
export default function ProposalReview({ projectId }: ProposalReviewProps) {
  const [filePath, setFilePath] = useState('');
  const [instruction, setInstruction] = useState('');
  const [proposedContent, setProposedContent] = useState('');
  const [proposal, setProposal] = useState<CodeChangeProposal | null>(null);
  const [proposals, setProposals] = useState<CodeChangeProposal[]>([]);
  const [message, setMessage] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [loadingProposals, setLoadingProposals] = useState(false);
  const [loading, setLoading] = useState(false);
  useEffect(() => {
  if (projectId === null) {
    setProposals([]);
    setProposal(null);
    return;
  }

  let cancelled = false;

  async function loadProposals() {
    try {
      setLoadingProposals(true);
      setMessage('');

      const result = await getProjectProposals(projectId!);

      if (!cancelled) {
        setProposals(result);

        const latestProposal =
          result.find((item) => item.status === 'pending') ??
          result[0] ??
          null;

        setProposal(latestProposal);
      }
    } catch (error) {
      if (!cancelled) {
        setMessage(
          error instanceof Error
            ? error.message
            : 'Failed to load project proposals.'
        );
      }
    } finally {
      if (!cancelled) {
        setLoadingProposals(false);
      }
    }
  }

  loadProposals();

  return () => {
    cancelled = true;
  };
}, [projectId]);
  const changes = diffLines(
    proposal?.original_content ?? '',
    proposal?.proposed_content ?? ''
);
  async function handleCreate() {
    try {
      setLoading(true);
      setMessage('');
      if (!projectId) {
        setMessage('Please select a project first.');
        return;
      }

       const result = await createCodeChangeProposal(
            projectId,
            filePath,
            proposedContent
        );

      setProposal(result);
      setProposals((previous) => [result, ...previous]);
      setMessage('Proposal created. Review it before deciding.');
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Failed to create proposal'
      );
    } finally {
      setLoading(false);
    }
  }
  async function handleGenerate() {
  try {
    setLoading(true);
    setMessage('');
    if (!projectId) {
        setMessage('Please select a project first.');
        return;
    }

    const result = await generateCodeChangeProposal(
      projectId,
      filePath,
      instruction
    );

    setProposal(result);
    setProposals((previous) => [result, ...previous]);
    setMessage('AI proposal generated. Review it before deciding.');
  } catch (error) {
    setMessage(
      error instanceof Error
        ? error.message
        : 'Failed to generate AI proposal'
    );
  } finally {
    setLoading(false);
  }
}
  async function handleDecision(decision: 'approve' | 'reject') {
    if (!proposal) return;

    try {
      setLoading(true);
      setMessage('');

      const result = await decideCodeChangeProposal(proposal.id, decision);

      const updatedProposal = {
        ...proposal,
        status: decision === 'approve' ? 'applied' : 'rejected',
      };

      setProposal(updatedProposal);

      setProposals((previous) =>
        previous.map((item) =>
           item.id === updatedProposal.id ? updatedProposal : item
        )
      );

      setMessage(result.message);
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : 'Decision failed'
      );
    } finally {
      setLoading(false);
    }
  }
  async function handleDelete() {
  if (!proposal || proposal.status !== 'pending') return;

  const confirmed = window.confirm(
    `Are you sure you want to delete Proposal #${proposal.id}? This action cannot be undone.`
  );

  if (!confirmed) return;

  try {
    setLoading(true);
    setMessage('');

    await deleteCodeChangeProposal(proposal.id);

    const remainingProposals = proposals.filter(
      (item) => item.id !== proposal.id
    );

    setProposals(remainingProposals);
    setProposal(remainingProposals[0] ?? null);

    setMessage('Pending proposal deleted successfully.');
  } catch (error) {
    setMessage(
      error instanceof Error ? error.message : 'Failed to delete proposal.'
    );
  } finally {
    setLoading(false);
  }
}
  const filteredProposals =
  statusFilter === 'all'
    ? proposals
    : proposals.filter((item) => item.status === statusFilter);

return (
  <section className="proposal-workspace">
    <div className="proposal-header">
  <h2>Code Change Approval</h2>
  <p>Generate code changes with AI and review them before applying.</p>

  {projectId===null && (
    <p className="project-error">
      Please select a project to create or review code proposals.
    </p>
  )}

  {projectId!==null && (
    <p className="project-success">
      Active Project ID: {projectId}
    </p>
  )}
</div>

    <div className="proposal-form">
      <div className="form-field">
        <label>Project file path</label>
        <input
          value={filePath}
          onChange={(event) => setFilePath(event.target.value)}
          placeholder="backend/app/main.py"
        />
      </div>

      <div className="form-field">
        <label>AI Change Instruction</label>
        <textarea
          value={instruction}
          onChange={(event) => setInstruction(event.target.value)}
          placeholder="Describe what you want the AI to change..."
          rows={4}
        />
      </div>

      <button
        className="generate-button"
        onClick={handleGenerate}
        disabled={!projectId ||loading || !filePath.trim() || !instruction.trim()}
      >
        {loading ? 'Generating...' : 'Generate AI Proposal'}
      </button>

      <div className="manual-divider">
        <span>OR CREATE A MANUAL PROPOSAL</span>
      </div>

      <div className="form-field">
        <label>Proposed file content</label>
        <textarea
          value={proposedContent}
          onChange={(event) => setProposedContent(event.target.value)}
          placeholder="Enter the complete replacement content..."
          rows={6}
        />
      </div>

      <button
        className="manual-button"
        onClick={handleCreate}
        disabled={!projectId ||loading || !filePath.trim()}
      >
        Create Manual Proposal
      </button>
    </div>

    {proposals.length > 0 && (
  <div className="proposal-history">
  <div className="history-heading">
    <h3>Proposal History</h3>
    <span className="history-count">
      {filteredProposals.length} Proposals
    </span>
  </div>

  {loadingProposals ? (
    <p className="history-message">Loading proposals...</p>
  ) : proposals.length === 0 ? (
    <div className="history-empty">
      <p>No proposals yet</p>
      <span>Create an AI or manual proposal to get started.</span>
    </div>
  ) : (
    <>
      <label htmlFor="proposal-status-filter">
        Filter by status
      </label>

      <select
        id="proposal-status-filter"
        className="history-select"
        value={statusFilter}
        onChange={(event) => {
          const newFilter = event.target.value;
          setStatusFilter(newFilter);

          const matching = newFilter === 'all'
            ? proposals
            : proposals.filter((item) => item.status === newFilter);

          if (!matching.some((item) => item.id === proposal?.id)) {
            setProposal(matching[0] ?? null);
          }
        }}
      >
        <option value="all">All Proposals</option>
        <option value="pending">Pending</option>
        <option value="applied">Applied</option>
        <option value="rejected">Rejected</option>
      </select>

      {filteredProposals.length > 0 ? (
        <>
          <label htmlFor="proposal-history-select">
            Select proposal
          </label>

          <select
            id="proposal-history-select"
            className="history-select"
            value={
              filteredProposals.some((item) => item.id === proposal?.id)
                ? proposal!.id
                : ''
            }
            onChange={(event) => {
              const selected = proposals.find(
                (item) => item.id === Number(event.target.value)
              );

              setProposal(selected ?? null);
            }}
          >
            {filteredProposals.map((item) => (
              <option key={item.id} value={item.id}>
                #{item.id} | {item.file_path} | {item.status.toUpperCase()}
              </option>
            ))}
          </select>
        </>
      ) : (
        <p className="history-message">
          No {statusFilter} proposals found.
        </p>
      )}

      {proposal && filteredProposals.some(
        (item) => item.id === proposal.id
      ) && (
        <div className="history-details">
          <span className={`history-status ${proposal.status}`}>
            {proposal.status.toUpperCase()}
          </span>

          <span className="history-date">
            Created: {new Date(proposal.created_at).toLocaleString()}
          </span>
        </div>
      )}
    </>
  )}
</div>
)}

{proposal && (
  <div className="proposal-result">
    <div className="result-header">
      <h3>Proposal #{proposal.id}</h3>
      <span className={`status-badge ${proposal.status}`}>
        {proposal.status.toUpperCase()}
      </span>
    </div>

    <p className="proposal-file">
      File: <strong>{proposal.file_path}</strong>
    </p>

    <div className="code-section">
      <h4>Code Changes</h4>

      <div className="diff-legend">
        <span className="legend-added">+ Added</span>
        <span className="legend-removed">− Removed</span>
        <span className="legend-unchanged">Unchanged</span>
      </div>

      <div className="diff-view">
        {changes.map((part, index) => {
          const lines = part.value.split('\n');

          if (lines[lines.length - 1] === '') {
            lines.pop();
          }

          return lines.map((line, lineIndex) => (
            <div
              key={`${index}-${lineIndex}`}
              className={`diff-line ${
                part.added
                  ? 'diff-added'
                  : part.removed
                    ? 'diff-removed'
                    : 'diff-unchanged'
              }`}
            >
              <span className="diff-marker">
                {part.added ? '+' : part.removed ? '-' : ' '}
              </span>
              <span>{line || ' '}</span>
            </div>
          ));
        })}
      </div>
    </div>

    {proposal.status === 'pending' && (
      <div className="decision-actions">
        <button
          className="approve-button"
          onClick={() => handleDecision('approve')}
          disabled={loading}
        >
          Approve Changes
        </button>

        <button
          className="reject-button"
          onClick={() => handleDecision('reject')}
          disabled={loading}
        >
          Reject Changes
        </button>
        <button
  className="delete-button"
  onClick={handleDelete}
  disabled={loading}
>
  Delete Proposal
</button>
      </div>
    )}
  </div>
)}

{message && (
  <p className="proposal-message">{message}</p>
)}
  </section>
);
}