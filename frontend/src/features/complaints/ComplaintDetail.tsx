import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { clearSelection, updateComplaint } from "./complaintsSlice";
import { severityClass, statusLabel, STATUS_ORDER } from "./labels";
import type { ComplaintStatus } from "./types";

export function ComplaintDetail() {
  const dispatch = useAppDispatch();
  const { items, selectedId, updating, updateError } = useAppSelector(
    (state) => state.complaints,
  );
  const complaint = items.find((c) => c.id === selectedId);

  if (!complaint) return null;

  const isClosed = complaint.status === "closed";

  const handleStatusChange = (newStatus: ComplaintStatus) => {
    if (newStatus === complaint.status) return;
    dispatch(updateComplaint({ id: complaint.id, changes: { status: newStatus } }));
  };

  return (
    <div className="complaint-detail">
      <button type="button" className="back-link" onClick={() => dispatch(clearSelection())}>
        ← Back to all complaints
      </button>

      <div className="detail-header">
        <h2>{complaint.product_name}</h2>
        <span className={severityClass[complaint.severity]}>{complaint.severity}</span>
      </div>

      <dl className="detail-fields">
        <dt>Batch number</dt>
        <dd>{complaint.batch_number}</dd>
        <dt>Strength</dt>
        <dd>{complaint.strength ?? "—"}</dd>
        <dt>Customer</dt>
        <dd>{complaint.customer_name}</dd>
        <dt>Affected quantity</dt>
        <dd>{complaint.affected_quantity ?? "—"}</dd>
        <dt>Description</dt>
        <dd>{complaint.description}</dd>
        <dt>Logged</dt>
        <dd>{new Date(complaint.created_at).toLocaleString()}</dd>
        <dt>Last updated</dt>
        <dd>{new Date(complaint.updated_at).toLocaleString()}</dd>
      </dl>

      <div className="detail-risk-card">
        <h3>AI Risk Assessment</h3>
        <dl>
          <dt>Priority</dt>
          <dd>{complaint.priority ?? "—"}</dd>
          <dt>Suggested next action</dt>
          <dd>{complaint.ai_suggested_next_action ?? "—"}</dd>
          <dt>Reasoning</dt>
          <dd>{complaint.ai_reasoning ?? "—"}</dd>
        </dl>
      </div>

      <div className="status-workflow">
        <h3>Status</h3>
        <div className="status-steps">
          {STATUS_ORDER.map((s) => (
            <button
              key={s}
              type="button"
              className={`status-step ${s === complaint.status ? "status-step-current" : ""}`}
              onClick={() => handleStatusChange(s)}
              disabled={updating || isClosed}
            >
              {statusLabel[s]}
            </button>
          ))}
        </div>
        {isClosed && (
          <p className="form-hint">
            This complaint is closed — a filed regulatory record can't be reopened by
            editing status.
          </p>
        )}
        {updateError && <p className="error-text">{updateError}</p>}
      </div>
    </div>
  );
}
