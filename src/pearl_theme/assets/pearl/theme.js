// Keep the range current even on static builds. Without JS it reads “2020–present”.
const years = document.querySelector("[data-pearl-years]");
if (years) {
  const start = years.dataset.pearlYears;
  const end = new Date().getFullYear();
  years.textContent = end > Number(start) ? `${start}–${end}` : start;
}

// The desktop rails and the compact navigation share the same link targets.
const drawer = document.querySelector("#pearl-drawer");
document.querySelector(".pearl-open").addEventListener("click", () => drawer.showModal());
drawer.addEventListener("click", (event) => {
  const outside = event.clientX > drawer.getBoundingClientRect().right;
  if (event.target.closest("a") || (event.target === drawer && outside)) drawer.close();
});

// Expose the native search dialog and its layers from the open shadow root
// on focus, without relying on Zensical's minified class names.
document.addEventListener("focusin", event => {
  const panel = event.target.shadowRoot?.querySelector('dialog > div:has(input[name="search"])');
  const backdrop = panel?.previousElementSibling;
  if (!backdrop?.matches("div:empty")) return;
  panel.parentElement.part.add("pearl-search-dialog");
  backdrop.part.add("pearl-search-backdrop");
  panel.part.add("pearl-search-panel");
});

const tabs = document.querySelector(".pearl-tabs");
const selected = tabs.querySelector(".md-tabs__item--active");
if (selected) {
  selected.querySelector("a").setAttribute("aria-current", "true");
  tabs.scrollLeft = selected.offsetLeft - (tabs.clientWidth - selected.offsetWidth) / 2;
}

const sections = Array.from(document.querySelectorAll(".pearl-right a"), (link) => ({
  link,
  heading: document.querySelector(`#${CSS.escape(decodeURIComponent(link.hash.slice(1)))}`),
})).filter((item) => item.heading);

if (sections.length) {
  const menu = document.querySelector(".pearl-menu");
  let active;
  function updateOutline() {
    const threshold = menu.offsetHeight + 30;
    const section = sections.findLast((item) => item.heading.getBoundingClientRect().top <= threshold)
      || sections[0];
    if (active !== section.link) {
      active?.removeAttribute("aria-current");
      active = section.link;
      active.setAttribute("aria-current", "location");
    }
  }
  updateOutline();
  window.addEventListener("scroll", updateOutline, { passive: true });
  window.addEventListener("resize", updateOutline);
}
