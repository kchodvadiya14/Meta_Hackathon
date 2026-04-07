export default function Controls({
  task,
  mode,
  loading,
  autoRunning,
  onTaskChange,
  onModeChange,
  onReset,
  onStep,
  onAutoRun,
}) {
  return (
    <section className="panel controls-panel">
      <div className="panel-header">
        <div>
          <h2>Control Center</h2>
          <p>Switch tasks, reset the map, and navigate manually or with A*.</p>
        </div>
      </div>

      <label className="field">
        <span>Task</span>
        <select value={task} onChange={(event) => onTaskChange(event.target.value)} disabled={loading || autoRunning}>
          <option value="easy">easy</option>
          <option value="medium">medium</option>
          <option value="hard">hard</option>
        </select>
      </label>

      <div className="segmented">
        <button type="button" className={mode === "manual" ? "active" : ""} onClick={() => onModeChange("manual")} disabled={loading}>
          Manual
        </button>
        <button type="button" className={mode === "auto" ? "active" : ""} onClick={() => onModeChange("auto")} disabled={loading}>
          Auto
        </button>
      </div>

      <div className="control-actions">
        <button type="button" onClick={onReset} disabled={loading}>
          Reset
        </button>
        <button type="button" onClick={onAutoRun} disabled={loading || autoRunning}>
          {autoRunning ? "Running A*" : "Run A* Path"}
        </button>
      </div>

      {mode === "manual" ? (
        <div className="dpad">
          <button type="button" className="up" onClick={() => onStep(0)} disabled={loading || autoRunning}>
            Up
          </button>
          <button type="button" className="left" onClick={() => onStep(2)} disabled={loading || autoRunning}>
            Left
          </button>
          <button type="button" className="down" onClick={() => onStep(1)} disabled={loading || autoRunning}>
            Down
          </button>
          <button type="button" className="right" onClick={() => onStep(3)} disabled={loading || autoRunning}>
            Right
          </button>
        </div>
      ) : (
        <div className="mode-note">
          <p>Auto mode follows the backend-generated A* route through every delivery point.</p>
        </div>
      )}
    </section>
  );
}
