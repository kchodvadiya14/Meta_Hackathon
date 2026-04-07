import { useMemo } from "react";
import { CircleMarker, MapContainer, Marker, Polyline, TileLayer, Tooltip } from "react-leaflet";
import L from "leaflet";

const INDIA = {
  latMin: 6.5,
  latMax: 37.5,
  lngMin: 68.0,
  lngMax: 97.5,
};

function toLatLng(point, width, height, projection) {
  const [x, y] = point;
  const latSpan = projection.latMax - projection.latMin;
  const lngSpan = projection.lngMax - projection.lngMin;
  const lat = projection.latMax - (y / Math.max(1, height - 1)) * latSpan;
  const lng = projection.lngMin + (x / Math.max(1, width - 1)) * lngSpan;
  return [lat, lng];
}

function buildProjection(map, anchors) {
  const fallback = INDIA;
  const source = anchors?.source;
  const destination = anchors?.destination;

  if (!map || !source || !destination) {
    return fallback;
  }

  const widthDiv = Math.max(1, map.width - 1);
  const heightDiv = Math.max(1, map.height - 1);

  let latMin = fallback.latMin;
  let latMax = fallback.latMax;
  let lngMin = fallback.lngMin;
  let lngMax = fallback.lngMax;

  if (source.y !== destination.y) {
    const latSpan = ((source.lat - destination.lat) * heightDiv) / (destination.y - source.y);
    const computedLatMax = source.lat + (source.y / heightDiv) * latSpan;
    const computedLatMin = computedLatMax - latSpan;
    if (Number.isFinite(computedLatMin) && Number.isFinite(computedLatMax)) {
      latMin = Math.min(computedLatMin, computedLatMax);
      latMax = Math.max(computedLatMin, computedLatMax);
    }
  } else {
    const pad = 2.2;
    latMin = Math.min(source.lat, destination.lat) - pad;
    latMax = Math.max(source.lat, destination.lat) + pad;
  }

  if (source.x !== destination.x) {
    const lngSpan = ((destination.lng - source.lng) * widthDiv) / (destination.x - source.x);
    const computedLngMin = source.lng - (source.x / widthDiv) * lngSpan;
    const computedLngMax = computedLngMin + lngSpan;
    if (Number.isFinite(computedLngMin) && Number.isFinite(computedLngMax)) {
      lngMin = Math.min(computedLngMin, computedLngMax);
      lngMax = Math.max(computedLngMin, computedLngMax);
    }
  } else {
    const pad = 2.2;
    lngMin = Math.min(source.lng, destination.lng) - pad;
    lngMax = Math.max(source.lng, destination.lng) + pad;
  }

  latMin = Math.max(INDIA.latMin, latMin);
  latMax = Math.min(INDIA.latMax, latMax);
  lngMin = Math.max(INDIA.lngMin, lngMin);
  lngMax = Math.min(INDIA.lngMax, lngMax);

  if (latMax - latMin < 0.5 || lngMax - lngMin < 0.5) {
    return fallback;
  }

  return { latMin, latMax, lngMin, lngMax };
}

function makeDivIcon(className, label = "") {
  return L.divIcon({
    className: "",
    html: `<div class="${className}">${label}</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

export default function MapView({ snapshot, optimalPath, replayState, geocodeAnchors }) {
  const map = snapshot?.map;
  const projection = useMemo(() => buildProjection(map, geocodeAnchors), [map, geocodeAnchors]);

  const bounds = useMemo(() => {
    if (!map) {
      return null;
    }
    const topLeft = toLatLng([0, 0], map.width, map.height, projection);
    const bottomRight = toLatLng([map.width - 1, map.height - 1], map.width, map.height, projection);
    return [
      [Math.max(INDIA.latMin, bottomRight[0]), Math.max(INDIA.lngMin, topLeft[1])],
      [Math.min(INDIA.latMax, topLeft[0]), Math.min(INDIA.lngMax, bottomRight[1])],
    ];
  }, [map, projection]);

  if (!map || !bounds) {
    return <div className="h-full w-full" />;
  }

  const agentPoint = replayState || snapshot.state;
  const trail = snapshot.trail || [];

  const trailLine = trail.map((point) => toLatLng(point, map.width, map.height, projection));
  const optimalLine = (optimalPath || []).map((point) => toLatLng(point, map.width, map.height, projection));

  const agentIcon = makeDivIcon("agent-marker", "A");
  const destinationIcon = makeDivIcon("destination-marker");

  return (
    <div className="map-shell h-full w-full">
      <MapContainer bounds={bounds} scrollWheelZoom className="h-full w-full rounded-2xl shadow-panel">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {optimalLine.length > 1 && <Polyline positions={optimalLine} pathOptions={{ color: "#facc15", weight: 6, opacity: 0.85 }} />}
        {trailLine.length > 1 && <Polyline positions={trailLine} pathOptions={{ color: "#3b82f6", weight: 5, opacity: 0.9 }} />}

        {(map.obstacles || []).map((obstacle) => (
          <CircleMarker key={`obs-${obstacle[0]}-${obstacle[1]}`} center={toLatLng(obstacle, map.width, map.height, projection)} radius={6} pathOptions={{ color: "#374151", fillColor: "#374151", fillOpacity: 0.9 }}>
            <Tooltip direction="top" offset={[0, -8]}>Blocked zone</Tooltip>
          </CircleMarker>
        ))}

        {(map.destinations || []).map((destination) => (
          <Marker key={`dst-${destination[0]}-${destination[1]}`} position={toLatLng(destination, map.width, map.height, projection)} icon={destinationIcon}>
            <Tooltip direction="top" offset={[0, -8]}>Destination</Tooltip>
          </Marker>
        ))}

        <Marker position={toLatLng(agentPoint, map.width, map.height, projection)} icon={agentIcon}>
          <Tooltip direction="top" offset={[0, -8]}>Agent</Tooltip>
        </Marker>
      </MapContainer>
    </div>
  );
}
