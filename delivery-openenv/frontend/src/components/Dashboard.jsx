export default function Dashboard({ error, snapshot, loading, autoRunning }) {
  if (error) {
    return (
      <section className="rounded-2xl border border-rose-200 bg-white/95 p-4 shadow-panel">
        <h2 className="text-lg font-semibold">Mission Dashboard</h2>
        <p className="mt-2 text-sm text-rose-600">{error}</p>
      </section>
    );
  }

  if (!snapshot) {
    return (
      <section className="rounded-2xl border border-slate-200/90 bg-white/95 p-4 shadow-panel">
        <h2 className="text-lg font-semibold">Mission Dashboard</h2>
        <p className="mt-2 text-sm text-slate-500">{loading ? "Loading route data..." : "Reset a task to begin."}</p>
      </section>
    );
  }

  const metrics = snapshot.metrics;
  const cards = [
    { label: "Steps Taken", value: metrics.steps_taken },
    { label: "Total Reward", value: Number(metrics.total_reward).toFixed(2) },
    { label: "Fuel Cost", value: Number(metrics.fuel_cost).toFixed(2) },
    { label: "Efficiency", value: `${Number(metrics.efficiency_pct).toFixed(1)}%` },
    { label: "Task Score", value: Number(metrics.task_score).toFixed(1) },
  ];

  return (
    <section className="rounded-3xl border border-slate-200/90 bg-white/95 p-4 shadow-panel backdrop-blur sm:p-5">
      <h2 className="text-lg font-semibold">Mission Dashboard</h2>
      <p className="mt-1 text-sm text-slate-500">
        {autoRunning ? "Auto mode in progress" : snapshot.done ? "All deliveries completed" : "Live mission telemetry"}
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {cards.map((card) => (
          <article key={card.label} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{card.label}</p>
            <p className="mt-1 text-2xl font-semibold text-slate-900">{card.value}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
