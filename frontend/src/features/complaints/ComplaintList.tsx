import { useEffect } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { fetchComplaints } from "./complaintsSlice";
import type { ComplaintSeverity, ComplaintStatus } from "./types";

const severityClass: Record<ComplaintSeverity, string> = {
  critical: "badge badge-critical",
  major: "badge badge-major",
  minor: "badge badge-minor",
};

const statusLabel: Record<ComplaintStatus, string> = {
  new: "New",
  under_investigation: "Under Investigation",
  root_cause_identified: "Root Cause Identified",
  capa_assigned: "CAPA Assigned",
  closed: "Closed",
};

export function ComplaintList() {
  const dispatch = useAppDispatch();
  const { items, status, error } = useAppSelector((state) => state.complaints);

  useEffect(() => {
    dispatch(fetchComplaints());
  }, [dispatch]);

  if (status === "loading" && items.length === 0) {
    return <p className="form-hint">Loading complaints…</p>;
  }

  if (status === "failed") {
    return <p className="error-text">Failed to load complaints: {error}</p>;
  }

  if (items.length === 0) {
    return <p className="form-hint">No complaints logged yet.</p>;
  }

  return (
    <table className="complaint-table">
      <thead>
        <tr>
          <th>Product</th>
          <th>Batch</th>
          <th>Customer</th>
          <th>Severity</th>
          <th>Status</th>
          <th>Logged</th>
        </tr>
      </thead>
      <tbody>
        {items.map((c) => (
          <tr key={c.id}>
            <td>{c.product_name}</td>
            <td>{c.batch_number}</td>
            <td>{c.customer_name}</td>
            <td>
              <span className={severityClass[c.severity]}>{c.severity}</span>
            </td>
            <td>{statusLabel[c.status]}</td>
            <td>{new Date(c.created_at).toLocaleString()}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
