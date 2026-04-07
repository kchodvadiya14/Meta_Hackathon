import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Tooltip, Legend);

export default function ChartsPanel({ rewardSeries, snapshot, optimalActions }) {
  const labels = rewardSeries.map((point) => point.step);

  const rewardData = {
    labels,
    datasets: [
      {
        label: "Total Reward",
        data: rewardSeries.map((point) => point.total),
        borderColor: "#2563eb",
        backgroundColor: "rgba(37,99,235,0.2)",
        tension: 0.35,
      },
    ],
  };

  const stepsComparison = {
    labels: ["Actual Steps", "Optimal Steps"],
    datasets: [
      {
        label: "Steps",
        data: [snapshot?.metrics?.steps_taken || 0, snapshot?.metrics?.optimal_steps || optimalActions.length || 0],
        backgroundColor: ["#3b82f6", "#facc15"],
      },
    ],
  };

  const baseOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
    },
  };

  return (
    <section className="rounded-3xl border border-slate-200/90 bg-white/95 p-4 shadow-panel backdrop-blur sm:p-5">
      <h2 className="text-lg font-semibold">Performance Analytics</h2>
      <p className="mt-1 text-sm text-slate-500">Reward trend and step efficiency compared with optimal route.</p>

      <div className="mt-4 grid gap-4">
        <div className="h-44 rounded-xl border border-slate-200 p-2">
          <Line data={rewardData} options={baseOptions} />
        </div>
        <div className="h-40 rounded-xl border border-slate-200 p-2">
          <Bar data={stepsComparison} options={baseOptions} />
        </div>
      </div>
    </section>
  );
}
