export function badgeClass(state) {
  if (!state) return "unknown";
  const normalized = String(state).toLowerCase();
  if (normalized === "deploying") return "deploying";
  if (normalized === "running") return "running";
  if (
    normalized === "created" ||
    normalized === "restarting" ||
    normalized === "paused" ||
    normalized === "exiting"
  ) {
    return normalized;
  }
  if (
    normalized === "exited" ||
    normalized === "stopped" ||
    normalized === "dead" ||
    normalized === "not_found"
  ) {
    return normalized;
  }
  return "unknown";
}

export function stateTextClass(state) {
  return "state-text " + badgeClass(state);
}

export function formatDuration(totalSeconds) {
  if (totalSeconds === null || totalSeconds === undefined || isNaN(totalSeconds)) {
    return "n/a";
  }
  const secs = Math.max(0, Math.floor(Number(totalSeconds)));
  const d = Math.floor(secs / 86400);
  const h = Math.floor((secs % 86400) / 3600);
  const m = Math.floor((secs % 3600) / 60);
  const s = secs % 60;
  if (d > 0) return d + "d " + h + "h " + m + "m";
  if (h > 0) return h + "h " + m + "m " + s + "s";
  if (m > 0) return m + "m " + s + "s";
  return s + "s";
}

export function formatTimestamp(ts) {
  if (!ts) return "n/a";
  const d = new Date(ts);
  if (isNaN(d.getTime())) return "n/a";
  return d.toLocaleString();
}
