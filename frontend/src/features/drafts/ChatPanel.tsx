import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { useAppDispatch, useAppSelector } from "../../app/hooks";
import { sendChatMessage, startDraft, uploadDocument } from "./draftSlice";

export function ChatPanel() {
  const dispatch = useAppDispatch();
  const draft = useAppSelector((state) => state.draft.current);
  const sending = useAppSelector((state) => state.draft.sending);
  const uploading = useAppSelector((state) => state.draft.uploading);
  const error = useAppSelector((state) => state.draft.error);
  const [message, setMessage] = useState("");
  const fileInputRef = useRef<HTMLInputElement>(null);

  const ensureDraftId = async (): Promise<string | undefined> => {
    if (draft?.id) return draft.id;
    const result = await dispatch(startDraft());
    if (!startDraft.fulfilled.match(result)) return undefined;
    return result.payload.id;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const content = message.trim();
    if (!content) return;

    const draftId = await ensureDraftId();
    if (!draftId) return;

    setMessage("");
    await dispatch(sendChatMessage({ draftId, content }));
  };

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ""; // allow re-selecting the same file later
    if (!file) return;

    const draftId = await ensureDraftId();
    if (!draftId) return;

    await dispatch(uploadDocument({ draftId, file }));
  };

  const history = draft?.chat_history ?? [];

  return (
    <div className="chat-panel">
      <h2>AI Co-Pilot</h2>
      <p className="form-hint">
        Describe the complaint in plain English, or upload a complaint PDF/email — the AI
        extracts the details and fills the form on the left.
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

      <div className="file-upload-row">
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.eml,.txt,application/pdf,message/rfc822,text/plain"
          onChange={handleFileChange}
          hidden
        />
        <button
          type="button"
          className="file-upload-button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
        >
          {uploading ? "Processing document…" : "📎 Upload complaint PDF/email"}
        </button>
      </div>
    </div>
  );
}
