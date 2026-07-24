import { DraftForm } from "./DraftForm";
import { ChatPanel } from "./ChatPanel";
import { RiskAssessmentCard } from "./RiskAssessmentCard";
import { InsightsPanel } from "./InsightsPanel";

interface DraftWorkspaceProps {
  onSaved: () => void;
}

export function DraftWorkspace({ onSaved }: DraftWorkspaceProps) {
  return (
    <>
      <section className="panel panel-form">
        <DraftForm onSaved={onSaved} />
      </section>

      <section className="panel panel-copilot">
        <ChatPanel />
        <RiskAssessmentCard />
        <InsightsPanel />
      </section>
    </>
  );
}
