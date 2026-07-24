import { useEffect, useState } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { fetchComplaints } from "../complaints/complaintsSlice";
import type { ComplaintSeverity } from "../complaints/types";
import { resetDraft, saveDraft, startDraft, updateDraftFields } from "./draftSlice";

const emptyFields = {
  product_name: "",
  batch_number: "",
  strength: "",
  customer_name: "",
  affected_quantity: "",
  severity: "minor" as ComplaintSeverity,
  description: "",
};

type Fields = typeof emptyFields;

interface DraftFormProps {
  onSaved: () => void;
}

export function DraftForm({ onSaved }: DraftFormProps) {
  const dispatch = useAppDispatch();
  const draft = useAppSelector((state) => state.draft.current);
  const saving = useAppSelector((state) => state.draft.saving);
  const saveError = useAppSelector((state) => state.draft.error);
  const [fields, setFields] = useState<Fields>(emptyFields);

  useEffect(() => {
    if (!draft) {
      setFields(emptyFields);
      return;
    }
    setFields({
      product_name: draft.product_name ?? "",
      batch_number: draft.batch_number ?? "",
      strength: draft.strength ?? "",
      customer_name: draft.customer_name ?? "",
      affected_quantity: draft.affected_quantity ?? "",
      severity: draft.severity ?? "minor",
      description: draft.description ?? "",
    });
  }, [draft]);

  const handleChange =
    (field: keyof Fields) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
      setFields((prev) => ({ ...prev, [field]: e.target.value }));
    };

  const syncField = async (field: keyof Fields, valueOverride?: string) => {
    let draftId = draft?.id;
    if (!draftId) {
      const result = await dispatch(startDraft());
      if (!startDraft.fulfilled.match(result)) return;
      draftId = result.payload.id;
    }
    const value = valueOverride ?? fields[field];
    await dispatch(updateDraftFields({ draftId, changes: { [field]: value } }));
  };

  const handleSave = async () => {
    if (!draft) return;
    const result = await dispatch(saveDraft(draft.id));
    if (saveDraft.fulfilled.match(result)) {
      dispatch(resetDraft());
      dispatch(fetchComplaints());
      onSaved();
    }
  };

  return (
    <div className="complaint-form">
      <h2>Log Customer Complaint</h2>
      <p className="form-hint">
        Driven by the AI Co-Pilot chat →. You can also edit any field here directly.
      </p>

      <label>
        Product name
        <input
          value={fields.product_name}
          onChange={handleChange("product_name")}
          onBlur={() => syncField("product_name")}
        />
      </label>

      <label>
        Batch number
        <input
          value={fields.batch_number}
          onChange={handleChange("batch_number")}
          onBlur={() => syncField("batch_number")}
        />
      </label>

      <label>
        Strength
        <input
          value={fields.strength}
          onChange={handleChange("strength")}
          onBlur={() => syncField("strength")}
          placeholder="e.g. 500mg"
        />
      </label>

      <label>
        Customer name
        <input
          value={fields.customer_name}
          onChange={handleChange("customer_name")}
          onBlur={() => syncField("customer_name")}
        />
      </label>

      <label>
        Affected quantity
        <input
          value={fields.affected_quantity}
          onChange={handleChange("affected_quantity")}
          onBlur={() => syncField("affected_quantity")}
          placeholder="e.g. 24 capsules"
        />
      </label>

      <label>
        Severity
        <select
          value={fields.severity}
          onChange={(e) => {
            const value = e.target.value;
            setFields((prev) => ({ ...prev, severity: value as ComplaintSeverity }));
            void syncField("severity", value);
          }}
        >
          <option value="minor">Minor</option>
          <option value="major">Major</option>
          <option value="critical">Critical</option>
        </select>
      </label>

      <label>
        Description
        <textarea
          rows={4}
          value={fields.description}
          onChange={handleChange("description")}
          onBlur={() => syncField("description")}
        />
      </label>

      {saveError && <p className="error-text">{saveError}</p>}

      <button type="button" onClick={handleSave} disabled={saving || !draft}>
        {saving ? "Saving…" : "Save Complaint"}
      </button>
    </div>
  );
}
