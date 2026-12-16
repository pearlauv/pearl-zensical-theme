// Hint at the next HTML document without intercepting clicks or running its scripts.
const config = document.querySelector("script[data-pearl-prefetch-root]");
const root = new URL(config.dataset.pearlPrefetchRoot, location.href);
const hinted = new Set();
const links = `:is(.pearl-tabs, .pearl-index, .pearl-path, .pearl-pager,
  .pearl-brand, [data-pearl-project], [data-pagefind-body]) a[href]`;
const reducedData = matchMedia("(prefers-reduced-data: reduce)");

function pagePath(path) {
  return path.replace(/\/index\.html?$/i, "/");
}

// Don't speculate on arbitrary endpoints just because they share the host.
function isDocPage(link) {
  return link.origin === location.origin && /^https?:$/.test(link.protocol)
    && !link.username && !link.password && !link.search
    && link.pathname.startsWith(root.pathname)
    && /(?:\/|\.html?)$/i.test(link.pathname) && !/\/api\//i.test(link.pathname)
    && pagePath(link.pathname) !== pagePath(location.pathname);
}

function prefetch(link) {
  if (navigator.connection?.saveData || reducedData.matches) return;
  if (!link.isConnected || !isDocPage(link) || link.closest("[data-no-prefetch]")) return;
  if (link.matches('[download], [rel~="external" i], [target]:not([target="_self" i])')) return;

  // Different fragments in a document share one response.
  const url = link.origin + link.pathname;
  if (hinted.has(url)) return;
  hinted.add(url);

  if (HTMLScriptElement.supports?.("speculationrules")) {
    const rules = document.createElement("script");
    rules.type = "speculationrules";
    rules.textContent = JSON.stringify({ prefetch: [{ urls: [url] }] });
    document.head.append(rules);
  } else {
    const hint = document.createElement("link");
    hint.rel = "prefetch";
    hint.href = url;
    document.head.append(hint);
  }
}

function onIntent(event) {
  const link = event.target.closest(links);
  if (!(link instanceof HTMLAnchorElement)) return;
  if (event.type === "pointerdown") {
    if (event.pointerType === "touch" && event.isPrimary) prefetch(link);
    return;
  }
  // Moving between a card's label and arrow isn't a new hover.
  if (event.pointerType === "touch" || link.contains(event.relatedTarget)) return;
  const leave = event.type === "focusin" ? "blur" : "pointerleave";
  const timer = setTimeout(() => prefetch(link), 160);
  link.addEventListener(leave, () => clearTimeout(timer), { once: true });
}

document.addEventListener("pointerover", onIntent);
document.addEventListener("focusin", onIntent);
document.addEventListener("pointerdown", onIntent, { passive: true });
