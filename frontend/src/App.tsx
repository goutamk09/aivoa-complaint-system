import { ComplaintForm } from "./features/complaints/ComplaintForm";
import { ComplaintList } from "./features/complaints/ComplaintList";

function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <h1>AIVOA — Customer Complaint Management</h1>
      </header>

      <main className="app-main">
        <section className="panel panel-form">
          <ComplaintForm />
        </section>

        <section className="panel panel-list">
          <h2>Complaints</h2>
          <ComplaintList />
        </section>
      </main>
    </div>
  );
}

export default App;
