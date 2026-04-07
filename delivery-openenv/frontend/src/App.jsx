import { useEffect, useMemo, useState } from "react";

import ChartsPanel from "./components/ChartsPanel.jsx";
import ControlPanel from "./components/ControlPanel.jsx";
import Dashboard from "./components/Dashboard.jsx";
import MapView from "./components/MapView.jsx";
import { geocodeAddress, getOptimalPath, previewPath, resetEnv, stepEnv } from "./services/api";

const AUTO_DELAY = 400;
const ADDRESS_GRID_SIZE = 48;
const TASK_PRESETS = {
  easy: { width: 8, height: 8, start: [0, 0], destination: [7, 7] },
  medium: { width: 10, height: 10, start: [0, 0], destination: [9, 9] },
  hard: { width: 12, height: 12, start: [0, 0], destination: [11, 11] },
};

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export default function App() {
  const [task, setTask] = useState("easy");
  const [mode, setMode] = useState("manual");
  const [loading, setLoading] = useState(false);
  const [autoRunning, setAutoRunning] = useState(false);
  const [error, setError] = useState("");
  const [snapshot, setSnapshot] = useState(null);
  const [optimalPath, setOptimalPath] = useState([]);
  const [optimalActions, setOptimalActions] = useState([]);
  const [rewardSeries, setRewardSeries] = useState([]);
  const [replayActive, setReplayActive] = useState(false);
  const [replayIndex, setReplayIndex] = useState(0);
  const [source, setSource] = useState([0, 0]);
  const [destination, setDestination] = useState([7, 7]);
  const [sourceAddress, setSourceAddress] = useState("");
  const [destinationAddress, setDestinationAddress] = useState("");
  const [geocodeLoading, setGeocodeLoading] = useState(false);
  const [sourceGeo, setSourceGeo] = useState(null);
  const [destinationGeo, setDestinationGeo] = useState(null);

  const trail = snapshot?.trail || [];

  const replayState = useMemo(() => {
    if (!replayActive || !trail.length) {
      return null;
    }
    return trail[Math.min(replayIndex, trail.length - 1)];
  }, [replayActive, replayIndex, trail]);

  async function bootstrap(selectedTask, isCancelled = () => false, routeOverride = null) {
    setLoading(true);
    setError("");
    setAutoRunning(false);

    try {
      const startPayload = routeOverride?.source || null;
      const destinationPayload = routeOverride?.destination || null;
      const resetData = await resetEnv(selectedTask, startPayload, destinationPayload, ADDRESS_GRID_SIZE);
      const optimalData = await getOptimalPath();
      if (isCancelled()) {
        return;
      }

      setSnapshot(resetData);
      setOptimalPath(optimalData.path || []);
      setOptimalActions(optimalData.actions || []);
      setRewardSeries([{ step: 0, reward: 0, total: resetData.metrics.total_reward || 0 }]);
      setReplayActive(false);
      setReplayIndex(0);
      setSource(resetData.map?.start || source);
      setDestination(resetData.map?.destination || destination);
    } catch (err) {
      if (!isCancelled()) {
        setError(err.message || "Failed to initialize task");
      }
    } finally {
      if (!isCancelled()) {
        setLoading(false);
      }
    }
  }

  useEffect(() => {
    let cancelled = false;
    void bootstrap(task, () => cancelled);
    return () => {
      cancelled = true;
    };
  }, [task]);

  useEffect(() => {
    const preset = TASK_PRESETS[task];
    if (!preset) {
      return;
    }
    setSource([...preset.start]);
    setDestination([...preset.destination]);
    setSourceGeo(null);
    setDestinationGeo(null);
  }, [task]);

  useEffect(() => {
    if (mode !== "auto" || autoRunning || loading) {
      return;
    }
    void handleAutoRun();
  }, [mode]);

  useEffect(() => {
    if (!Array.isArray(source) || !Array.isArray(destination)) {
      return;
    }

    let cancelled = false;

    async function refreshPreview() {
      try {
        const preview = await previewPath(task, source, destination, ADDRESS_GRID_SIZE);
        if (cancelled) {
          return;
        }
        setOptimalPath(preview.path || []);
        setOptimalActions(preview.actions || []);
      } catch {
        if (!cancelled) {
          setOptimalPath([]);
          setOptimalActions([]);
        }
      }
    }

    // Auto-refresh preview on source/destination change
    const timer = setTimeout(() => {
      void refreshPreview();
    }, 300);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [task, source, destination]);

  // Auto-reset environment when source or destination changes after initial setup
  useEffect(() => {
    if (!snapshot || loading || autoRunning) {
      return;
    }

    // Check if current route matches source and destination
    const sourceMatch = snapshot.map?.start && 
      snapshot.map.start[0] === source[0] && 
      snapshot.map.start[1] === source[1];
    
    const destMatch = snapshot.map?.destination && 
      snapshot.map.destination[0] === destination[0] && 
      snapshot.map.destination[1] === destination[1];

    // If either source or destination has changed, update the route
    if (!sourceMatch || !destMatch) {
      const timer = setTimeout(() => {
        void bootstrap(task, () => false, { source, destination });
      }, 600);

      return () => clearTimeout(timer);
    }
  }, [source, destination, snapshot, task, loading, autoRunning]);

  async function handleStep(action) {
    if (!snapshot || loading || autoRunning || snapshot.done) {
      return;
    }

    setLoading(true);
    setError("");

    try {
      const next = await stepEnv(action);
      setSnapshot(next);
      setRewardSeries((prev) => [
        ...prev,
        {
          step: next.metrics.steps_taken,
          reward: next.reward,
          total: next.metrics.total_reward,
        },
      ]);
    } catch (err) {
      setError(err.message || "Step failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleAutoRun() {
    if (!snapshot || snapshot.done || autoRunning || loading) {
      return;
    }

    setMode("auto");
    setAutoRunning(true);
    setError("");

    let guard = 0;
    const maxAutoSteps = Math.max(120, (snapshot.map?.width || 12) * (snapshot.map?.height || 12) * 6);

    try {
      while (guard < maxAutoSteps) {
        guard += 1;
        const optimalData = await getOptimalPath();
        const actions = optimalData.actions || [];

        setOptimalPath(optimalData.path || []);
        setOptimalActions(actions);

        if (!actions.length) {
          break;
        }

        const next = await stepEnv(actions[0]);
        setSnapshot(next);
        setRewardSeries((prev) => [
          ...prev,
          {
            step: next.metrics.steps_taken,
            reward: next.reward,
            total: next.metrics.total_reward,
          },
        ]);

        if (next.done) {
          break;
        }

        await sleep(AUTO_DELAY);
      }
    } catch (err) {
      setError(err.message || "Auto mode failed");
    } finally {
      setAutoRunning(false);
      setMode("manual");
    }
  }

  function handleReplay() {
    if (trail.length < 2 || replayActive) {
      return;
    }
    setReplayActive(true);
    setReplayIndex(0);
  }

  function clampValue(value, min, max) {
    const parsed = Number.parseInt(value, 10);
    if (Number.isNaN(parsed)) {
      return min;
    }
    return Math.max(min, Math.min(max, parsed));
  }

  function updateSource(index, value) {
    const bounds = snapshot?.map || { width: ADDRESS_GRID_SIZE, height: ADDRESS_GRID_SIZE };
    const max = index === 0 ? bounds.width - 1 : bounds.height - 1;
    setSourceGeo(null);
    setSource((prev) => {
      const next = [...prev];
      next[index] = clampValue(value, 0, max);
      return next;
    });
  }

  function updateDestination(index, value) {
    const bounds = snapshot?.map || { width: ADDRESS_GRID_SIZE, height: ADDRESS_GRID_SIZE };
    const max = index === 0 ? bounds.width - 1 : bounds.height - 1;
    setDestinationGeo(null);
    setDestination((prev) => {
      const next = [...prev];
      next[index] = clampValue(value, 0, max);
      return next;
    });
  }

  function handleCustomReset() {
    void bootstrap(task, () => false, { source, destination });
  }

  async function resolveAddress(kind) {
    const input = kind === "source" ? sourceAddress : destinationAddress;
    if (!input.trim()) {
      return;
    }

    setGeocodeLoading(true);
    setError("");
    try {
      const data = await geocodeAddress(input, task, ADDRESS_GRID_SIZE);
      const coords = [data.x, data.y];
      if (kind === "source") {
        setSource(coords);
        setSourceGeo({ lat: data.latitude, lng: data.longitude, x: data.x, y: data.y });
      } else {
        setDestination(coords);
        setDestinationGeo({ lat: data.latitude, lng: data.longitude, x: data.x, y: data.y });
      }
    } catch (err) {
      setError(err.message || "Unable to resolve address");
    } finally {
      setGeocodeLoading(false);
    }
  }

  const mapBounds = snapshot?.map || { width: ADDRESS_GRID_SIZE, height: ADDRESS_GRID_SIZE };

  useEffect(() => {
    if (!replayActive) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      setReplayIndex((index) => {
        const next = index + 1;
        if (next >= trail.length) {
          setReplayActive(false);
          return index;
        }
        return next;
      });
    }, 320);

    return () => window.clearInterval(timer);
  }, [replayActive, trail.length]);

  return (
    <div className="min-h-screen w-full bg-mesh px-3 py-4 sm:px-5 sm:py-6 lg:px-7">
      <div className="mx-auto w-full max-w-[1560px]">
        <header className="rounded-3xl border border-amber-100 bg-white/85 p-5 shadow-panel backdrop-blur md:p-6">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-amber-700">Urban Navigation Console</p>
          <h1 className="mt-2 text-2xl font-semibold leading-tight text-slate-900 md:text-3xl">Delivery Route Optimization</h1>
          <p className="mt-2 max-w-3xl text-sm text-slate-600 md:text-base">
            Tactical map operations with manual controls, live A* assistance, route replay, and mission-grade performance analytics.
          </p>
        </header>

        <main className="mt-4 grid gap-4 xl:grid-cols-[340px_minmax(0,1fr)]">
          <div className="xl:sticky xl:top-6 xl:self-start">
            <ControlPanel
              task={task}
              mode={mode}
              loading={loading}
              autoRunning={autoRunning}
              canReplay={trail.length > 1}
              optimalActions={optimalActions}
              source={source}
              destination={destination}
              sourceAddress={sourceAddress}
              destinationAddress={destinationAddress}
              geocodeLoading={geocodeLoading}
              maxX={mapBounds.width - 1}
              maxY={mapBounds.height - 1}
              onTaskChange={setTask}
              onModeChange={setMode}
              onSourceChange={updateSource}
              onDestinationChange={updateDestination}
              onSourceAddressChange={setSourceAddress}
              onDestinationAddressChange={setDestinationAddress}
              onResolveSource={() => void resolveAddress("source")}
              onResolveDestination={() => void resolveAddress("destination")}
              onReset={handleCustomReset}
              onStep={handleStep}
              onAutoRun={() => void handleAutoRun()}
              onReplay={handleReplay}
            />
          </div>

          <div className="grid gap-4">
            <section className="rounded-3xl border border-slate-200/80 bg-white/80 p-2 shadow-panel backdrop-blur sm:p-3">
              <div className="h-[42vh] min-h-[320px] w-full overflow-hidden rounded-2xl sm:h-[48vh] lg:h-[56vh]">
                <MapView
                  snapshot={snapshot}
                  optimalPath={optimalPath}
                  replayState={replayState}
                  geocodeAnchors={{ source: sourceGeo, destination: destinationGeo }}
                />
              </div>
            </section>

            <div className="grid gap-4 2xl:grid-cols-2">
              <Dashboard error={error} snapshot={snapshot} loading={loading} autoRunning={autoRunning} />
              <ChartsPanel rewardSeries={rewardSeries} snapshot={snapshot} optimalActions={optimalActions} />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
