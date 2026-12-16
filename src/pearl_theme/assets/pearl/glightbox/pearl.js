// Zensical initializes the gallery. Configure that instance, not a second one.
(() => {
  let trigger;
  document.addEventListener("click", event => {
    const link = event.target.closest("a.glightbox");
    if (link) trigger = link;
  }, true);

  function setZoom(button, enlarged) {
    button.title = enlarged ? "Zoom out" : "Zoom in";
    button.setAttribute("aria-label", button.title);
    button.classList.toggle("is-zoomed", enlarged);
  }

  function open() {
    const modal = document.getElementById("glightbox-body");
    const close = modal.querySelector(".gclose");
    const zoom = document.querySelector("#pearl-figure-actions").content
      .querySelector(".pearl-zoom").cloneNode(true);
    close.before(zoom);
    modal.setAttribute("aria-label", "Image viewer");
    modal.setAttribute("aria-modal", "true");
    close.focus({ preventScroll: true });

    // GLightbox only zooms to native pixel width. Allow vector images to
    // grow beyond that, with a scrollable viewport for panning.
    function toggleZoom() {
      const media = modal.querySelector(".current .gslide-image");
      const image = media?.querySelector("img");
      if (!image?.naturalWidth) return;
      const width = image.clientWidth;
      const enlarged = media.classList.toggle("pearl-enlarged");
      media.style.setProperty("--pearl-zoom-width", `${width * 2}px`);
      image.style.removeProperty("transform");
      setZoom(zoom, enlarged);
      if (enlarged) {
        media.scrollLeft = (media.scrollWidth - media.clientWidth) / 2;
        media.scrollTop = (media.scrollHeight - media.clientHeight) / 2;
      }
    }
    zoom.addEventListener("click", toggleZoom);
    enablePanning(modal, toggleZoom, close);
    modal.addEventListener("keydown", handleKeys);
  }

  function enablePanning(modal, toggleZoom, close) {
    // While enlarged, dragging pans the diagram instead of swiping slides.
    for (const type of ["touchstart", "touchmove", "touchend", "touchcancel"]) {
      modal.addEventListener(type, event => {
        if (event.target.closest(".pearl-enlarged")) event.stopPropagation();
      }, { capture: true, passive: true });
    }
    let drag;
    modal.addEventListener("pointerdown", event => {
      if (!event.isPrimary || event.button !== 0) return;
      drag = null;
      const media = event.target.closest(".pearl-enlarged");
      if (!media || !event.target.matches("img")) return;
      event.preventDefault();
      event.target.setPointerCapture(event.pointerId);
      drag = { media, x: event.clientX, y: event.clientY, left: media.scrollLeft, top: media.scrollTop };
    });
    modal.addEventListener("pointermove", event => {
      if (!drag || !event.target.hasPointerCapture(event.pointerId)) return;
      const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
      if (Math.hypot(dx, dy) > 3) drag.moved = true;
      drag.media.scrollTo(drag.left - dx, drag.top - dy);
    });
    modal.addEventListener("click", event => {
      if (event.target.matches(".gslide-image img")) {
        if (!drag?.moved) toggleZoom();
      } else if (!event.target.closest(".gbtn, .gslide-media, .gslide-description")) {
        close.click();
      }
    });
  }

  function handleKeys(event) {
    const modal = event.currentTarget;
    if (event.key === "Tab") {
      const buttons = [...modal.querySelectorAll(".gbtn:not(.disabled,.glightbox-button-hidden)")];
      const index = buttons.indexOf(document.activeElement);
      event.preventDefault();
      event.stopPropagation();
      buttons[(index + (event.shiftKey ? -1 : 1) + buttons.length) % buttons.length].focus();
    }
    const media = modal.querySelector(".current .pearl-enlarged");
    if (!media || !event.key.startsWith("Arrow")) return;
    event.stopPropagation();
    event.preventDefault();
    const x = Number(event.key === "ArrowRight") - Number(event.key === "ArrowLeft");
    const y = Number(event.key === "ArrowDown") - Number(event.key === "ArrowUp");
    media.scrollBy(x * 80, y * 80);
  }

  window.GLightboxOptions = {
    ...window.GLightboxOptions,
    zoomable: false,
    draggable: false,
    closeOnOutsideClick: false,
    onOpen: open,
    beforeSlideChange(previous) {
      previous.slide?.querySelector(".pearl-enlarged")?.classList.remove("pearl-enlarged");
      const zoom = document.querySelector("#glightbox-body .pearl-zoom");
      if (zoom) setZoom(zoom, false);
    },
    onClose() {
      trigger?.focus({ preventScroll: true });
      trigger = null;
    },
  };
})();
