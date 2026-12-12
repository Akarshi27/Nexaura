interface AmbientBubblesProps {
  cursor: { x: number; y: number; active: boolean };
}

function bubbleOffset(
  cursor: { x: number; y: number; active: boolean },
  anchorX: number,
  anchorY: number,
  strength = 55,
): string {
  if (!cursor.active) return 'translate3d(0px, 0px, 0px) scale(1)';
  const dx = anchorX - cursor.x;
  const dy = anchorY - cursor.y;
  const dist = Math.hypot(dx, dy);
  const radius = 0.58;
  if (dist < radius && dist > 0.001) {
    const push = (1 - dist / radius) * strength;
    const tx = ((dx / dist) * push).toFixed(1);
    const ty = ((dy / dist) * push).toFixed(1);
    const sc = (1 + (1 - dist / radius) * 0.055).toFixed(3);
    return `translate3d(${tx}px, ${ty}px, 0px) scale(${sc})`;
  }
  const driftX = ((cursor.x - 0.5) * 10).toFixed(1);
  const driftY = ((cursor.y - 0.5) * 10).toFixed(1);
  return `translate3d(${driftX}px, ${driftY}px, 0px) scale(1)`;
}

export function AmbientBubbles({ cursor }: AmbientBubblesProps) {
  return (
    <div className="chat-ambient-bg" aria-hidden="true">
      <div className="ambient-bubble bubble-cyan" style={{ transform: bubbleOffset(cursor, 0.14, 0.22, 55) }} />
      <div className="ambient-bubble bubble-peach" style={{ transform: bubbleOffset(cursor, 0.54, 0.18, 55) }} />
      <div className="ambient-bubble bubble-mint1" style={{ transform: bubbleOffset(cursor, 0.84, 0.16, 68) }} />
      <div className="ambient-bubble bubble-lavender" style={{ transform: bubbleOffset(cursor, 0.86, 0.48, 55) }} />
      <div className="ambient-bubble bubble-mint2" style={{ transform: bubbleOffset(cursor, 0.14, 0.78, 55) }} />
      <div className="ambient-bubble bubble-orange" style={{ transform: bubbleOffset(cursor, 0.45, 0.86, 68) }} />
      <div className="ambient-bubble bubble-sky" style={{ transform: bubbleOffset(cursor, 0.78, 0.84, 68) }} />
      <div className="ambient-crescent" />
    </div>
  );
}
