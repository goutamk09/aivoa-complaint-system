import { useAppSelector } from "../../app/hooks";

export function RiskAssessmentCard() {
  const draft = useAppSelector((state) => state.draft.current);

  const hasAssessment = draft?.severity || draft?.ai_suggested_next_action;

  return (
    <div className="risk-card">
      <h3>AI Co-Pilot Risk Assessment</h3>
      {!hasAssessment ? (
        <p className="form-hint">
          Not yet assessed — send a message or upload a complaint document to the left and
          this fills in automatically.
        </p>
      ) : (
        <dl>
          <dt>Severity</dt>
          <dd>{draft?.severity ?? "—"}</dd>
          <dt>Priority</dt>
          <dd>{draft?.priority ?? "—"}</dd>
          <dt>Suggested next action</dt>
          <dd>{draft?.ai_suggested_next_action ?? "—"}</dd>
          <dt>Reasoning</dt>
          <dd>{draft?.ai_reasoning ?? "—"}</dd>
        </dl>
      )}
    </div>
  );
}
