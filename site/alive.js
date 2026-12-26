/* The light that follows the pointer along a box's border. Everything else that moves is CSS (style.css). */
if (matchMedia("(hover: hover)").matches) {
  document.querySelectorAll(".project, .course, .skill, .badge").forEach((card) => {
    card.addEventListener("pointermove", (e) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", e.clientX - r.left + "px");
      card.style.setProperty("--my", e.clientY - r.top + "px");
    }, { passive: true });
  });
}
