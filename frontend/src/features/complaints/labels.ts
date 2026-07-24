import type { ComplaintSeverity, ComplaintStatus } from "./types";

export const severityClass: Record<ComplaintSeverity, string> = {
  critical: "badge badge-critical",
  major: "badge badge-major",
  minor: "badge badge-minor",
};

export const statusLabel: Record<ComplaintStatus, string> = {
  new: "New",
  under_investigation: "Under Investigation",
  root_cause_identified: "Root Cause Identified",
  capa_assigned: "CAPA Assigned",
  closed: "Closed",
};

export const STATUS_ORDER: ComplaintStatus[] = [
  "new",
  "under_investigation",
  "root_cause_identified",
  "capa_assigned",
  "closed",
];
