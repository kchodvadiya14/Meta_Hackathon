const ACTIONS = [
  { label: "Up", code: 0, className: "col-start-2 row-start-1" },
  { label: "Left", code: 2, className: "col-start-1 row-start-2" },
  { label: "Down", code: 1, className: "col-start-2 row-start-2" },
  { label: "Right", code: 3, className: "col-start-3 row-start-2" },
];

export default function ControlPanel({
  task,
  mode,
  loading,
  autoRunning,
  canReplay,
  optimalActions,
  source,
  destination,
  sourceAddress,
  destinationAddress,
  geocodeLoading,
  maxX,
  maxY,
  onTaskChange,
  onModeChange,
  onSourceChange,
  onDestinationChange,
  onSourceAddressChange,
  onDestinationAddressChange,
  onResolveSource,
  onResolveDestination,
  onReset,
  onStep,
  onAutoRun,
  onReplay,
}) {
  const actionToInstruction = {
    0: "Go up",
    1: "Go down",
    2: "Go left",
    3: "Go right",
  };

  const upcoming = (optimalActions || []).slice(0, 5).map((action, index) => `${index + 1}. ${actionToInstruction[action] || "Move"}`);

  return (
    <aside className="max-h-[calc(100vh-3rem)] overflow-y-auto rounded-3xl border border-slate-200/90 bg-white/95 p-4 shadow-panel backdrop-blur sm:p-5">
      <h2 className="text-xl font-semibold text-slate-900">Control Panel</h2>
      <p className="mt-1 text-sm text-slate-500">Manual drive, auto-optimize, or replay mission history.</p>

      <div className="mt-4 space-y-3">
        <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">Task</label>
        <select
          className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
          value={task}
          onChange={(event) => onTaskChange(event.target.value)}
          disabled={loading || autoRunning}
        >
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
      </div>

      <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Custom Route</p>
        <p className="mt-1 text-xs text-slate-500">Set source and destination within bounds x: 0-{maxX}, y: 0-{maxY}</p>

        <div className="mt-3 space-y-2">
          <label className="block text-xs text-slate-600">
            Source Address
            <div className="mt-1 grid grid-cols-[1fr_auto] gap-2">
              <input
                type="text"
                value={sourceAddress}
                onChange={(event) => onSourceAddressChange(event.target.value)}
                disabled={loading || autoRunning || geocodeLoading}
                placeholder="e.g. Connaught Place, New Delhi"
                className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={onResolveSource}
                disabled={loading || autoRunning || geocodeLoading || !sourceAddress.trim()}
                className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
              >
                {geocodeLoading ? "Locating" : "Use"}
              </button>
            </div>
          </label>

          <label className="block text-xs text-slate-600">
            Destination Address
            <div className="mt-1 grid grid-cols-[1fr_auto] gap-2">
              <input
                type="text"
                value={destinationAddress}
                onChange={(event) => onDestinationAddressChange(event.target.value)}
                disabled={loading || autoRunning || geocodeLoading}
                placeholder="e.g. Jaipur Railway Station"
                className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
              />
              <button
                type="button"
                onClick={onResolveDestination}
                disabled={loading || autoRunning || geocodeLoading || !destinationAddress.trim()}
                className="rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
              >
                {geocodeLoading ? "Locating" : "Use"}
              </button>
            </div>
          </label>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-2">
          <label className="text-xs text-slate-600">
            Source X
            <input
              type="number"
              min={0}
              max={maxX}
              value={source[0]}
              onChange={(event) => onSourceChange(0, event.target.value)}
              disabled={loading || autoRunning}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Source Y
            <input
              type="number"
              min={0}
              max={maxY}
              value={source[1]}
              onChange={(event) => onSourceChange(1, event.target.value)}
              disabled={loading || autoRunning}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Destination X
            <input
              type="number"
              min={0}
              max={maxX}
              value={destination[0]}
              onChange={(event) => onDestinationChange(0, event.target.value)}
              disabled={loading || autoRunning}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-xs text-slate-600">
            Destination Y
            <input
              type="number"
              min={0}
              max={maxY}
              value={destination[1]}
              onChange={(event) => onDestinationChange(1, event.target.value)}
              disabled={loading || autoRunning}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-sm"
            />
          </label>
        </div>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-2">
        <button
          type="button"
          className={mode === "manual" ? "rounded-xl bg-slate-900 px-3 py-2 text-sm font-medium text-white" : "rounded-xl bg-slate-200 px-3 py-2 text-sm font-medium text-slate-700"}
          onClick={() => onModeChange("manual")}
        >
          Manual Mode
        </button>
        <button
          type="button"
          className={mode === "auto" ? "rounded-xl bg-slate-900 px-3 py-2 text-sm font-medium text-white" : "rounded-xl bg-slate-200 px-3 py-2 text-sm font-medium text-slate-700"}
          onClick={() => onModeChange("auto")}
        >
          Auto Mode
        </button>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-2">
        <button type="button" onClick={onReset} className="rounded-xl bg-cyan-600 px-3 py-2 text-sm font-medium text-white" disabled={loading}>
          Start / Reset
        </button>
        <button type="button" onClick={onAutoRun} className="rounded-xl bg-emerald-600 px-3 py-2 text-sm font-medium text-white" disabled={loading || autoRunning}>
          {autoRunning ? "Running" : "Run Auto"}
        </button>
      </div>

      <div className="mt-4 grid grid-cols-3 grid-rows-2 gap-2">
        {ACTIONS.map((action) => (
          <button
            key={action.label}
            type="button"
            onClick={() => onStep(action.code)}
            disabled={loading || autoRunning || mode !== "manual"}
            className={`${action.className} rounded-xl bg-blue-600 px-3 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50`}
          >
            {action.label}
          </button>
        ))}
      </div>

      <button
        type="button"
        onClick={onReplay}
        disabled={!canReplay || loading || autoRunning}
        className="mt-4 w-full rounded-xl bg-amber-500 px-3 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50"
      >
        Replay Route
      </button>

      <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Turn-by-turn</p>
        {upcoming.length ? (
          <ul className="mt-2 space-y-1 text-sm text-slate-700">
            {upcoming.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        ) : (
          <p className="mt-2 text-sm text-slate-500">No route available yet.</p>
        )}
      </div>
    </aside>
  );
}
