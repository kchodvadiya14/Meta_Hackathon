# delivery-openenv

Professional delivery route optimization system with a React map UI and a FastAPI backend.

## What It Includes

- Grid-based delivery environment
- Multiple task presets: easy, medium, hard
- A* route planning across multiple delivery points
- Optional dynamic obstacles for harder tasks
- Manual mode, auto mode, and replay controls
- Turn-by-turn action hints from the optimal plan
- Live dashboard for steps, reward, fuel cost, efficiency, deviation, and task score
- Chart panel for reward trend and steps vs optimal comparisons
- Path comparison view: agent path vs optimal A* path
- Deviation score metric to quantify how far actual movement diverges from optimal

## Project Structure

```text
delivery-openenv/
|-- backend/
|   |-- main.py
|   |-- api/
|   |   |-- routes.py
|   |-- env/
|   |   |-- delivery_env.py
|   |   |-- tasks.py
|   |-- schemas/
|   |   |-- models.py
|   |-- inference.py
|   |-- requirements.txt
|   |-- Dockerfile
|
|-- frontend/
|   |-- tailwind.config.js
|   |-- postcss.config.js
|   |-- src/
|   |   |-- App.jsx
|   |   |-- components/
|   |   |   |-- ControlPanel.jsx
|   |   |   |-- MapView.jsx
|   |   |   |-- Dashboard.jsx
|   |   |   |-- ChartsPanel.jsx
|   |   |-- services/
|   |   |   |-- api.js
|   |   |-- index.css
|   |-- package.json
|
|-- README.md
```

## Backend Architecture

- `main.py`: FastAPI app bootstrap and CORS configuration.
- `api/routes.py`: HTTP endpoints for reset, step, state, metrics, and optimal path.
- `env/delivery_env.py`: grid environment, metrics, movement, and dynamic obstacles.
- `env/tasks.py`: task presets and route configuration.
- `inference.py`: A* route planner with multi-stop optimization.
- `schemas/models.py`: request/response models.

## API Endpoints

- `POST /reset` - initialize a task session
- `POST /step` - apply one action
- `GET /state` - read current environment state
- `GET /metrics` - fetch summarized run metrics
- `GET /optimal-path` - fetch the A* route for the active task

## Frontend Features

- Leaflet map rendering with OpenStreetMap tiles
- Visual overlays for:
	- optimal A* route
	- agent trail
	- dynamic markers for start, robot, destination, and obstacles
- Control panel:
	- task selector (`easy`, `medium`, `hard`)
	- mode selector (`manual`, `auto`)
	- step/reset/auto-run/replay actions
	- turn-by-turn preview based on upcoming optimal actions
- Dashboard cards and Chart.js analytics for route quality trends

## Path Comparison and Deviation

The UI overlays two paths:
- Agent Path (actual movement trail)
- Optimal Path (backend A* route)

The dashboard computes and displays `deviation_score`:

`deviation_score = max(0, (actual_steps - optimal_steps) / max(1, optimal_steps))`

Interpretation:
- `0.0` means the run is at or better than optimal path length.
- Higher values indicate more divergence from the optimal route.

## Run Locally

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`
Backend: `http://localhost:8000`

## Docker (Backend)

```bash
cd backend
docker build -t delivery-openenv-backend .
docker run -p 8000:8000 delivery-openenv-backend
```

---

## 🚀 OpenEnv Submission

This project is ready for competition submission. See [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) for complete pre-submission validation.

### Quick Start for Inference

1. **Set environment variables:**
   ```bash
   export HF_TOKEN="your-huggingface-token"
   export API_BASE_URL="https://router.huggingface.co/v1"
   export MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"
   export TASK_NAME="easy"  # or "medium" or "hard"
   ```

2. **Run inference script:**
   ```bash
   python inference.py
   ```

3. **Expected output format:**
   ```
   [START] task=easy env=delivery-openenv model=Qwen/Qwen2.5-72B-Instruct
   [STEP] step=1 action=right reward=0.00 done=false error=null
   [STEP] step=2 action=down reward=0.00 done=false error=null
   [END] success=true steps=2 score=0.90 rewards=0.00,0.00
   ```

### Validate Submission

```bash
python validate-submission.py
```

All 8 checks must pass before submission:
- ✅ Environment Variables documentation
- ✅ Inference Script structure
- ✅ Dockerfile validity
- ✅ OpenEnv Configuration (openenv.yaml)
- ✅ Typed Models (Pydantic)
- ✅ API Endpoints (/reset, /step, /state)
- ✅ Tasks and Graders (3 tasks, scores in [0.0, 1.0])
- ✅ Dependencies (requirements.txt)

### Scoring

Tasks are graded based on efficiency:
- **Easy**: max 20 steps for perfect score (score = 1.0 - steps/20)
- **Medium**: max 40 steps for perfect score (score = 1.0 - steps/40)
- **Hard**: max 70 steps for perfect score (score = 1.0 - steps/70)

Scores are computed in the [0.0, 1.0] range.
- 1.0: Optimal or near-optimal pathfinding
- 0.5: Twice the optimal number of steps
- 0.0: Failed to reach goal or exceeded bounds
