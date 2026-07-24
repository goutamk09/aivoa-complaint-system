import { useState, type FormEvent } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { sendChatMessage, startDraft } from "./draftSlice";

export function ChatPanel() {
  const dispatch = useAppDispatch();
  const draft = useAppSelector((state) => state.draft.current);
  const sending = useAppSelector((state) => state.draft.sending);
  const error = useAppSelector((state) => state.draft.error);
  const [message, setMessage] = useState("");

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const content = message.trim();
    if (!content) return;

    let draftId = draft?.id;
    if (!draftId) {
      const result = await dispatch(startDraft());
      if (!startDraft.fulfilled.match(result)) return;
      draftId = result.payload.id;
    }

    setMessage("");
    await dispatch(sendChatMessage({ draftId, content }));
  };

  const history = draft?.chat_history ?? [];

  return (
    <div className="chat-panel">
      <h2>AI Co-Pilot</h2>
      <p className="form-hint">
        Describe the complaint in plain English. (Full extraction ships in Phase 4 — this
        panel already logs the conversation end to end.)
      </p>

      <div className="chat-history">
        {history.length === 0 && (
          <p className="form-hint chat-empty">
            e.g. "Apollo Pharmacy reported discolored capsules in amoxicillin capsules 500 mg"
          </p>
        )}
        {history.map((msg, idx) => (
          <div key={idx} className={`chat-message chat-message-${msg.role}`}>
            {msg.content}
          </div>
        ))}
      </div>

      {error && <p className="error-text">{error}</p>}

      <form className="chat-input-row" onSubmit={handleSubmit}>
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Describe the complaint…"
        />
        <button type="submit" disabled={sending || !message.trim()}>
          {sending ? "Sending…" : "Send"}
        </button>
      </form>
    </div>
  );
}
