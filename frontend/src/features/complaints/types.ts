export type ComplaintSeverity = "critical" | "major" | "minor";

export type ComplaintStatus =
  | "new"
  | "under_investigation"
  | "root_cause_identified"
  | "capa_assigned"
  | "closed";

export interface Complaint {
  id: string;
  product_name: string;
  batch_number: string;
  strength: string | null;
  customer_name: string;
  description: string;
  affected_quantity: string | null;
  severity: ComplaintSeverity;
  status: ComplaintStatus;
  priority: number | null;
  ai_suggested_next_action: string | null;
  ai_reasoning: string | null;
  created_at: string;
  updated_at: string;
}

export interface ComplaintCreateInput {
  product_name: string;
  batch_number: string;
  strength?: string | null;
  customer_name: string;
  description: string;
  affected_quantity?: string | null;
  severity?: ComplaintSeverity;
  priority?: number | null;
}
