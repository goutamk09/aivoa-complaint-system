import { useState, type FormEvent } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { createComplaint } from "./complaintsSlice";
import type { ComplaintSeverity } from "./types";

const emptyForm = {
  product_name: "",
  batch_number: "",
  strength: "",
  customer_name: "",
  description: "",
  affected_quantity: "",
  severity: "minor" as ComplaintSeverity,
};

export function ComplaintForm() {
  const dispatch = useAppDispatch();
  const creating = useAppSelector((state) => state.complaints.creating);
  const createError = useAppSelector((state) => state.complaints.createError);
  const [form, setForm] = useState(emptyForm);

  const handleChange =
    (field: keyof typeof emptyForm) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
      setForm((prev) => ({ ...prev, [field]: e.target.value }));
    };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const result = await dispatch(
      createComplaint({
        ...form,
        strength: form.strength || null,
        affected_quantity: form.affected_quantity || null,
      }),
    );
    if (createComplaint.fulfilled.match(result)) {
      setForm(emptyForm);
    }
  };

  return (
    <form className="complaint-form" onSubmit={handleSubmit}>
      <h2>Log Customer Complaint</h2>
      <p className="form-hint">
        Manual entry for now — Phase 3 replaces this with the AI Co-Pilot chat panel.
      </p>

      <label>
        Product name
        <input required value={form.product_name} onChange={handleChange("product_name")} />
      </label>

      <label>
        Batch number
        <input required value={form.batch_number} onChange={handleChange("batch_number")} />
      </label>

      <label>
        Strength
        <input value={form.strength} onChange={handleChange("strength")} placeholder="e.g. 500mg" />
      </label>

      <label>
        Customer name
        <input required value={form.customer_name} onChange={handleChange("customer_name")} />
      </label>

      <label>
        Affected quantity
        <input
          value={form.affected_quantity}
          onChange={handleChange("affected_quantity")}
          placeholder="e.g. 24 capsules"
        />
      </label>

      <label>
        Severity
        <select value={form.severity} onChange={handleChange("severity")}>
          <option value="minor">Minor</option>
          <option value="major">Major</option>
          <option value="critical">Critical</option>
        </select>
      </label>

      <label>
        Description
        <textarea required rows={4} value={form.description} onChange={handleChange("description")} />
      </label>

      {createError && <p className="error-text">{createError}</p>}

      <button type="submit" disabled={creating}>
        {creating ? "Saving…" : "Save Complaint"}
      </button>
    </form>
  );
}
