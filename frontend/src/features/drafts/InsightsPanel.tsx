import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { checkInsights } from "./draftSlice";

function scoreClass(score: number): string {
  if (score >= 70) return "score-good";
  if (score >= 40) return "score-medium";
  return "score-poor";
}

export function InsightsPanel() {
  const dispatch = useAppDispatch();
  const draft = useAppSelector((state) => state.draft.current);
  const completeness = useAppSelector((state) => state.draft.completeness);
  const duplicates = useAppSelector((state) => state.draft.duplicates);
  const checking = useAppSelector((state) => state.draft.checkingInsights);

  return (
    <div className="insights-panel">
      <div className="insights-header">
        <h3>Bonus AI Checks</h3>
        <button
          type="button"
          className="insights-check-button"
          disabled={!draft || checking}
          onClick={() => draft && dispatch(checkInsights(draft.id))}
        >
          {checking ? "Checking…" : "🔍 Check completeness & duplicates"}
        </button>
      </div>

      {completeness && (
        <div className="completeness-result">
          <div className="completeness-score-row">
            <span className="form-hint">Completeness Checker</span>
            <span className={`completeness-score ${scoreClass(completeness.score)}`}>
              {completeness.score}/100
            </span>
          </div>
          {completeness.missing_items.length > 0 && (
            <ul className="completeness-missing">
              {completeness.missing_items.map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          )}
          <p className="form-hint">{completeness.notes}</p>
        </div>
      )}

      {duplicates.length > 0 && (
        <div className="duplicates-result">
          <span className="form-hint">Duplicate Complaint Detection</span>
          {duplicates.map((d) => (
            <div key={d.complaint_id} className={`duplicate-card duplicate-${d.confidence}`}>
              <strong>{d.product_name}</strong> — batch {d.batch_number}, {d.customer_name}{" "}
              <span className="badge badge-minor">{d.status}</span>
              <p className="form-hint">{d.reason}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
