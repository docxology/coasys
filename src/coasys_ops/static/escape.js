// Escape untrusted text before interpolating it into HTML text or attribute
// contexts. Fleet metadata, git output, and detected commands are untrusted
// (AGENTS.md) and must render as literal text, never markup.
export function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

// Only allow http(s) links from untrusted metadata; anything else becomes "#".
export function safeHref(url) {
  try {
    const parsed = new URL(url, window.location.origin);
    return parsed.protocol === "http:" || parsed.protocol === "https:" ? parsed.href : "#";
  } catch (_) {
    return "#";
  }
}
