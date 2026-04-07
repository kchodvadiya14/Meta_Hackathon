import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:8000",
  timeout: 15000,
});

function normalizeApiError(error, fallbackMessage) {
  if (error.response) {
    const detail = error.response.data?.detail;
    const message = typeof detail === "string" ? detail : fallbackMessage;
    return new Error(`${message} (HTTP ${error.response.status})`);
  }

  if (error.request) {
    return new Error("Cannot reach backend service at http://localhost:8000");
  }

  return new Error(error.message || fallbackMessage);
}

export async function resetEnv(task, start = null, destination = null, gridSize = null) {
  try {
    const payload = { task };
    if (start) {
      payload.start = start;
    }
    if (destination) {
      payload.destination = destination;
    }
    if (gridSize) {
      payload.grid_size = gridSize;
    }
    const { data } = await api.post("/reset", payload);
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to reset environment");
  }
}

export async function stepEnv(action) {
  try {
    const { data } = await api.post("/step", { action });
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to perform step action");
  }
}

export async function getState() {
  try {
    const { data } = await api.get("/state");
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to fetch state");
  }
}

export async function getOptimalPath() {
  try {
    const { data } = await api.get("/optimal-path");
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to fetch optimal path");
  }
}

export async function geocodeAddress(address, task, gridSize = null) {
  try {
    const { data } = await api.get("/geocode", {
      params: { address, task, grid_size: gridSize },
    });
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to convert address to map coordinates");
  }
}

export async function previewPath(task, start, destination, gridSize = null) {
  try {
    const { data } = await api.post("/preview-path", {
      task,
      start,
      destination,
      grid_size: gridSize,
    });
    return data;
  } catch (error) {
    throw normalizeApiError(error, "Failed to preview route");
  }
}
