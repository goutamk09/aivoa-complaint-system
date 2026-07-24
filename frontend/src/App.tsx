import { useState } from "react";
import { useAppSelector } from "./app/hooks";
import { ComplaintDetail } from "./features/complaints/ComplaintDetail";
import { ComplaintList } from "./features/complaints/ComplaintList";
import { DraftWorkspace } from "./features/drafts/DraftWorkspace";

type Tab = "new" | "list";

function App() {
  const [tab, setTab] = useState<Tab>("new");
  const selectedId = useAppSelector((state) => state.complaints.selectedId);

  return (
    <div className="app-shell">
      <header className="app-header">
        <h1>AIVOA — Customer Complaint Management</h1>
        <nav className="tab-nav">
          <button
            type="button"
            className={tab === "new" ? "tab-active" : ""}
            onClick={() => setTab("new")}
          >
            Log New Complaint
          </button>
          <button
            type="button"
            className={tab === "list" ? "tab-active" : ""}
            onClick={() => setTab("list")}
          >
            All Complaints
          </button>
        </nav>
      </header>

      <main className="app-main">
        {tab === "new" ? (
          <DraftWorkspace onSaved={() => setTab("list")} />
        ) : (
          <section className="panel panel-list panel-list-full">
            {selectedId ? (
              <ComplaintDetail />
            ) : (
              <>
                <h2>Complaints</h2>
                <ComplaintList />
              </>
            )}
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
