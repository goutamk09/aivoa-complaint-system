import type { ComplaintSeverity } from "../complaints/types";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  at: string;
}

export interface DraftSession {
  id: string;
  product_name: string | null;
  batch_number: string | null;
  strength: string | null;
  customer_name: string | null;
  description: string | null;
  affected_quantity: string | null;
  severity: ComplaintSeverity | null;
  priority: number | null;
  ai_suggested_next_action: string | null;
  ai_reasoning: string | null;
  chat_history: ChatMessage[];
  created_at: string;
  updated_at: string;
}

export type DraftFieldsUpdate = Partial<
  Omit<DraftSession, "id" | "chat_history" | "created_at" | "updated_at">
>;

export interface CompletenessResult {
  score: number;
  missing_items: string[];
  notes: string;
}

export interface DuplicateMatch {
  complaint_id: string;
  product_name: string;
  batch_number: string;
  customer_name: string;
  status: string;
  confidence: "high" | "medium";
  reason: string;
}
