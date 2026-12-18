// Scroll reveal: elements with [data-reveal] fade up once they enter the viewport.
// CSS keeps them visible when JavaScript is off or reduced motion is preferred.
(() => {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const observer =
    "IntersectionObserver" in window && !reduced
      ? new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              if (entry.isIntersecting) {
                entry.target.classList.add("is-visible");
                observer.unobserve(entry.target);
              }
            }
          },
          { rootMargin: "0px 0px -10% 0px", threshold: 0.1 },
        )
      : null;

  const reveal = (root) => {
    root.querySelectorAll("[data-reveal]:not(.is-visible)").forEach((el) => {
      if (observer) observer.observe(el);
      else el.classList.add("is-visible");
    });
  };
  reveal(document);
  // Content swapped in by htmx (Insights filters, "Load more").
  document.addEventListener("htmx:afterSettle", (event) => reveal(event.target));
})();

// Reading progress: [data-progress] is a bar scaled to how far the reader is
// through [data-progress-target].
(() => {
  const bar = document.querySelector("[data-progress]");
  const target = document.querySelector("[data-progress-target]");
  if (!bar || !target) return;
  let queued = false;
  const update = () => {
    queued = false;
    const rect = target.getBoundingClientRect();
    const total = rect.height - window.innerHeight;
    const done = total > 0 ? Math.min(1, Math.max(0, -rect.top / total)) : 1;
    bar.style.transform = `scaleX(${done})`;
  };
  const schedule = () => {
    if (!queued) {
      queued = true;
      requestAnimationFrame(update);
    }
  };
  addEventListener("scroll", schedule, { passive: true });
  addEventListener("resize", schedule, { passive: true });
  update();
})();

// "In this article": mark the section being read.
(() => {
  const links = [...document.querySelectorAll("[data-toc] a[href^='#']")];
  if (!links.length || !("IntersectionObserver" in window)) return;
  const byId = new Map(links.map((link) => [decodeURIComponent(link.hash.slice(1)), link]));
  const headings = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
  const visible = new Set();
  const mark = () => {
    const current = headings.find((h) => visible.has(h)) ?? headings.filter((h) => h.getBoundingClientRect().top < 0).pop();
    links.forEach((link) => link.removeAttribute("aria-current"));
    if (current) byId.get(current.id)?.setAttribute("aria-current", "true");
  };
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((e) => (e.isIntersecting ? visible.add(e.target) : visible.delete(e.target)));
      mark();
    },
    { rootMargin: "-96px 0px -60% 0px" },
  );
  headings.forEach((h) => observer.observe(h));
})();
