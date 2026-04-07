function keyOf(point) {
  return `${point[0]}-${point[1]}`;
}

function classNames(...parts) {
  return parts.filter(Boolean).join(" ");
}

export default function Grid({ snapshot, trailSet, optimalSet, currentState }) {
  const map = snapshot?.map;

  if (!map) {
    return (
      <section className="panel map-panel empty-map">
        <h2>Map</h2>
        <p>Loading route data...</p>
      </section>
    );
  }

  const obstacleSet = new Set((map.obstacles || []).map(keyOf));
  const deliverySet = new Set((map.delivery_points || []).map(keyOf));
  const completedSet = new Set((snapshot?.completed_points || []).map(keyOf));
  const remainingSet = new Set((snapshot?.remaining_points || []).map(keyOf));
  const destinationKey = keyOf(map.destination);
  const currentKey = keyOf(currentState);

  return (
    <section className="panel map-panel">
      <div className="panel-header">
        <div>
          <h2>Delivery Map</h2>
          <p>{map.width} x {map.height} grid with live route state</p>
        </div>
        <div className="legend">
          <span><i className="swatch road" />Road</span>
          <span><i className="swatch trail" />Trail</span>
          <span><i className="swatch optimal" />Optimal</span>
          <span><i className="swatch obstacle" />Obstacle</span>
          <span><i className="swatch delivery" />Delivery</span>
          <span><i className="swatch destination" />Destination</span>
          <span><i className="swatch agent" />Agent</span>
        </div>
      </div>

      <div
        className="map-grid"
        style={{
          gridTemplateColumns: `repeat(${map.width}, minmax(0, 1fr))`,
          "--cols": map.width,
          "--rows": map.height,
          "--agent-x": currentState[0],
          "--agent-y": currentState[1],
        }}
      >
        {Array.from({ length: map.width * map.height }).map((_, index) => {
          const x = index % map.width;
          const y = Math.floor(index / map.width);
          const key = `${x}-${y}`;
          const isObstacle = obstacleSet.has(key);
          const isDestination = key === destinationKey;
          const isDelivery = deliverySet.has(key);
          const isRemaining = remainingSet.has(key);
          const isCompleted = completedSet.has(key);
          const isTrail = trailSet.has(key);
          const isOptimal = optimalSet.has(key);

          let label = "";
          if (isObstacle) {
            label = "X";
          } else if (isDestination) {
            label = "D";
          } else if (isDelivery && isRemaining) {
            label = "P";
          } else if (isDelivery && isCompleted) {
            label = "✓";
          }

          return (
            <div
              key={key}
              className={classNames(
                "cell",
                isTrail && "trail",
                isOptimal && "optimal",
                isTrail && isOptimal && "trail-optimal",
                isTrail && "trail-animate",
                isOptimal && "optimal-animate",
                isDelivery && "delivery",
                isCompleted && "completed",
                isRemaining && "remaining",
                isDestination && "destination",
                isObstacle && "obstacle",
                key === currentKey && "agent-cell",
              )}
            >
              <span>{label}</span>
            </div>
          );
        })}

        <div className="agent-marker" aria-label={`Agent at ${currentKey}`}>
          <span>A</span>
        </div>
      </div>
    </section>
  );
}
