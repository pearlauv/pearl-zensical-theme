// Enhance Zensical's image links and the existing, usable-without-JS downloads.
const actions = document.querySelector("#pearl-figure-actions")?.content;
const article = document.querySelector("article[data-figure-downloads]");
let closeMenu;

function downloads(frame, footer, links, index) {
  const button = actions.querySelector(".pearl-download").cloneNode(true);
  const menu = document.createElement("span");
  menu.className = "pearl-downloads";
  menu.id = `pearl-downloads-${index}`;
  menu.hidden = true;
  button.setAttribute("aria-controls", menu.id);
  frame.append(button, menu);
  for (const link of links) {
    link.setAttribute("aria-label", link.textContent);
    link.textContent = link.textContent.replace(/^Download /, "");
    menu.append(link);
  }
  if (!footer.textContent.trim() && !footer.children.length) footer.remove();

  function close() {
    menu.hidden = true;
    button.setAttribute("aria-expanded", "false");
    closeMenu = null;
  }
  button.addEventListener("click", () => {
    if (!menu.hidden) return close();
    closeMenu?.();
    closeMenu = close;
    button.setAttribute("aria-expanded", "true");
    menu.hidden = false;
    // Small, left-aligned images may have less room than the menu.
    menu.style.translate = "";
    const left = menu.getBoundingClientRect().left;
    if (left < 8) menu.style.translate = `${8 - left}px 0`;
  });
  menu.addEventListener("click", event => {
    if (event.target.closest("a")) {
      close();
      button.focus({ preventScroll: true });
    }
  });
  frame.addEventListener("keydown", event => {
    if (event.key === "Escape" && !menu.hidden) {
      event.preventDefault();
      close();
      button.focus({ preventScroll: true });
    }
  });
  frame.addEventListener("focusout", event => {
    if (!menu.hidden && !frame.contains(event.relatedTarget)) close();
  });
}

function enhance(image, index) {
  const link = image.closest("a.glightbox");
  const figure = image.closest("figure.typst");
  const footer = figure?.querySelector("figcaption, .typst-downloads");
  const links = footer?.querySelectorAll("a[download]");
  const overlay = links?.length && article.dataset.figureDownloads === "overlay";
  if (!link && !overlay) return;

  const frame = document.createElement("span");
  frame.className = "pearl-picture";
  const media = link || image;
  media.replaceWith(frame);
  frame.append(media);
  if (link) {
    // Keep the native anchor as the only expand target, including for Tab.
    link.dataset.alt = image.alt;
    link.setAttribute("aria-haspopup", "dialog");
    link.setAttribute("aria-label", image.alt ? `Expand image: ${image.alt}` : "Expand image");
    link.append(actions.querySelector(".pearl-expand").cloneNode(true));
  }
  if (overlay) downloads(frame, footer, links, index);
}

if (article && actions) {
  article.querySelectorAll("figure.typst > img, a.glightbox > img").forEach(enhance);
  document.addEventListener("pointerdown", event => {
    if (!event.target.closest(".pearl-download, .pearl-downloads")) closeMenu?.();
  });
}
