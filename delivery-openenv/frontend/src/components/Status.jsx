export default function Status({ error, snapshot, efficiency, taskScore, loading, autoRunning }) {
  if (error) {
    return (
      <section className="panel dashboard-panel error-panel">
        <h2>Dashboard</h2>
        <p className="error-text">{error}</p>
      </section>
    );
  }

  if (!snapshot) {
    return (
      <section className="panel dashboard-panel">
        <h2>Dashboard</h2>
        <p>{loading ? "Loading route data..." : "Reset a task to begin."}</p>
      </section>
    );
  }

  const metrics = snapshot.metrics;
  const stateText = `(${snapshot.state[0]}, ${snapshot.state[1]})`;
  const deliveriesText = `${metrics.deliveries_completed} / ${metrics.deliveries_total}`;

  return (
    <section className="panel dashboard-panel">
      <div className="panel-header">
        <div>
          <h2>Dashboard</h2>
          <p>{autoRunning ? "Auto mode in progress" : snapshot.done ? "Route completed" : "Live route telemetry"}</p>
        </div>
      </div>

      <div className="dashboard-grid">
        <article>
          <span>Current state</span>
          <strong>{stateText}</strong>
        </article>
        <article>
          <span>Reward</span>
          <strong>{snapshot.reward.toFixed(2)}</strong>
        </article>
        <article>
          <span>Done status</span>
          <strong>{String(snapshot.done)}</strong>
        </article>
        <article>
          <span>Steps</span>
          <strong>{metrics.steps_taken}</strong>
        </article>
        <article>
          <span>Total reward</span>
          <strong>{metrics.total_reward.toFixed(2)}</strong>
        </article>
        <article>
          <span>Fuel cost</span>
          <strong>{metrics.fuel_cost.toFixed(2)}</strong>
        </article>
        <article>
          <span>Efficiency</span>
          <strong>{efficiency.toFixed(1)}%</strong>
        </article>
        <article>
          <span>Task score</span>
          <strong>{taskScore.toFixed(1)}</strong>
        </article>
        <article>
          <span>Deliveries</span>
          <strong>{deliveriesText}</strong>
        </article>
        <article>
          <span>Target</span>
          <strong>{snapshot.current_target ? `(${snapshot.current_target[0]}, ${snapshot.current_target[1]})` : "Complete"}</strong>
        </article>
      </div>
    </section>
  );
}
