(() => {
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  const header = document.querySelector("[data-header]");
  const menuButton = document.querySelector("[data-menu-button]");
  const nav = document.querySelector(".site-nav");

  const updateHeader = () => header?.classList.toggle("is-scrolled", window.scrollY > 36);
  updateHeader();
  window.addEventListener("scroll", updateHeader, { passive: true });

  if (menuButton && nav) {
    menuButton.addEventListener("click", () => {
      const open = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!open));
      nav.classList.toggle("is-open", !open);
      document.body.classList.toggle("menu-open", !open);
    });
    nav.addEventListener("click", (event) => {
      if (event.target.closest("a")) {
        nav.classList.remove("is-open");
        menuButton.setAttribute("aria-expanded", "false");
        document.body.classList.remove("menu-open");
      }
    });
  }

  const revealItems = document.querySelectorAll(".reveal");
  if (!reducedMotion && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -35px" });
    revealItems.forEach((item) => observer.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  }

  if (finePointer && !reducedMotion) {
    document.querySelectorAll(".magnetic").forEach((button) => {
      button.addEventListener("pointermove", (event) => {
        const rect = button.getBoundingClientRect();
        const x = (event.clientX - rect.left - rect.width / 2) * .12;
        const y = (event.clientY - rect.top - rect.height / 2) * .16;
        button.style.transform = `translate3d(${x}px,${y}px,0)`;
      });
      button.addEventListener("pointerleave", () => { button.style.transform = ""; });
    });
  }

  document.querySelectorAll("[data-hero-task]").forEach((button) => {
    button.addEventListener("click", () => {
      const rect = button.getBoundingClientRect();
      window.dispatchEvent(new CustomEvent("farben-splash", { detail: { x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 } }));
      window.setTimeout(() => { window.location.href = `/console?ai=${button.dataset.heroTask}`; }, reducedMotion ? 0 : 220);
    });
  });

  document.querySelectorAll("[data-typewriter]").forEach((element) => {
    const phrases = (element.dataset.phrases || "").split("|").filter(Boolean);
    if (phrases.length < 2 || reducedMotion) return;
    let phraseIndex = 0;
    let characterIndex = phrases[0].length;
    let deleting = true;
    const type = () => {
      const phrase = phrases[phraseIndex];
      characterIndex += deleting ? -1 : 1;
      element.textContent = phrase.slice(0, characterIndex);
      let delay = deleting ? 38 : 62;
      if (!deleting && characterIndex === phrase.length) {
        deleting = true;
        delay = 1450;
      } else if (deleting && characterIndex === 0) {
        deleting = false;
        phraseIndex = (phraseIndex + 1) % phrases.length;
        delay = 280;
      }
      window.setTimeout(type, delay);
    };
    window.setTimeout(type, 1200);
  });

  const media = document.querySelector("[data-solution-media]");
  const solutionRows = document.querySelectorAll("[data-solution-feature]");
  const activateSolution = (row) => {
    if (!media || !row) return;
    solutionRows.forEach((item) => item.classList.toggle("is-active", item === row));
    media.classList.add("is-changing");
    window.setTimeout(() => {
      media.querySelector("[data-solution-title]").textContent = row.dataset.title;
      media.querySelector("[data-solution-copy]").textContent = row.dataset.copy;
      media.querySelector("[data-solution-metric]").textContent = row.dataset.metric;
      media.querySelector("[data-solution-index]").textContent = String(Number(row.dataset.index) + 1).padStart(2, "0");
      media.dataset.active = row.dataset.index;
      media.classList.remove("is-changing");
    }, reducedMotion ? 0 : 160);
  };
  solutionRows.forEach((row) => {
    row.addEventListener("pointerenter", () => activateSolution(row));
    row.addEventListener("focus", () => activateSolution(row));
    row.addEventListener("click", () => activateSolution(row));
  });

  const liveProof = document.querySelector("[data-live-proof]");
  if (liveProof) {
    fetch("/api/health")
      .then((response) => response.ok ? response.json() : Promise.reject())
      .then((data) => {
        const counts = data.counts || {};
        ["customers", "transactions", "alerts"].forEach((key) => {
          const target = liveProof.querySelector(`[data-proof="${key}"]`);
          if (target && Number.isFinite(counts[key])) target.textContent = counts[key].toLocaleString();
        });
      })
      .catch(() => {});
  }

  const form = document.querySelector("[data-contact-form]");
  if (form) {
    const status = form.querySelector("[data-form-status]");
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      status.classList.remove("is-error");
      if (!form.reportValidity()) return;
      const fields = new FormData(form);
      const payload = Object.fromEntries(fields.entries());
      payload.consent = fields.get("consent") === "on";
      const isZh = payload.locale === "zh";
      status.textContent = isZh ? "正在提交……" : "Submitting…";
      const button = form.querySelector("button[type=submit]");
      button.disabled = true;
      try {
        const response = await fetch("/api/public/contact", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
        const data = await response.json();
        if (!response.ok) throw new Error("validation");
        form.reset();
        status.textContent = isZh ? `已收到您的咨询。参考编号：${data.reference_id}` : `Enquiry received. Your reference is ${data.reference_id}.`;
      } catch (error) {
        status.classList.add("is-error");
        status.textContent = isZh ? "提交未完成，请检查表单后重试。" : "The submission could not be completed. Check the form and try again.";
      } finally {
        button.disabled = false;
      }
    });
  }
})();
