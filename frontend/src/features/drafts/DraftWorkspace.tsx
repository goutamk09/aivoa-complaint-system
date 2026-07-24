import { DraftForm } from "./DraftForm";
import { ChatPanel } from "./ChatPanel";
import { RiskAssessmentCard } from "./RiskAssessmentCard";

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
      </section>
    </>
  );
}
