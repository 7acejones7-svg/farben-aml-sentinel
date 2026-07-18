(() => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (window.matchMedia("(pointer: coarse)").matches && window.innerWidth < 900) return;

  const canvas = document.createElement("canvas");
  canvas.id = "farben-splash-cursor";
  canvas.setAttribute("aria-hidden", "true");
  canvas.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:80;opacity:.72;mix-blend-mode:multiply";
  document.body.appendChild(canvas);
  const context = canvas.getContext("2d", { alpha: true });
  if (!context) return;

  const palette = [
    [0, 132, 255],
    [37, 99, 235],
    [79, 70, 229],
    [68, 214, 255],
  ];
  const particles = [];
  const pointer = { x: innerWidth / 2, y: innerHeight / 2, px: innerWidth / 2, py: innerHeight / 2, moved: false };
  let frame = 0;
  let active = !document.hidden;
  let lastEmission = 0;

  function resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 1.25);
    canvas.width = Math.floor(innerWidth * ratio);
    canvas.height = Math.floor(innerHeight * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  function emit(x, y, forceX, forceY, amount = 3, burst = false) {
    const now = performance.now();
    if (!burst && now - lastEmission < 14) return;
    lastEmission = now;
    for (let index = 0; index < amount; index += 1) {
      const color = palette[(particles.length + index) % palette.length];
      const spread = burst ? 5.5 : 1.8;
      particles.push({
        x: x + (Math.random() - .5) * 10,
        y: y + (Math.random() - .5) * 10,
        vx: forceX * .14 + (Math.random() - .5) * spread,
        vy: forceY * .14 + (Math.random() - .5) * spread,
        radius: (burst ? 18 : 11) + Math.random() * (burst ? 18 : 13),
        life: 1,
        decay: .012 + Math.random() * .012,
        color,
      });
    }
    if (particles.length > 150) particles.splice(0, particles.length - 150);
  }

  function move(event) {
    const x = event.clientX;
    const y = event.clientY;
    const dx = x - pointer.x;
    const dy = y - pointer.y;
    pointer.px = pointer.x;
    pointer.py = pointer.y;
    pointer.x = x;
    pointer.y = y;
    pointer.moved = true;
    emit(x, y, dx, dy, Math.max(2, Math.min(5, Math.round(Math.hypot(dx, dy) / 10))));
  }

  function splat(event) {
    emit(event.clientX, event.clientY, 0, 0, 18, true);
  }

  function drawParticle(particle) {
    const [red, green, blue] = particle.color;
    const gradient = context.createRadialGradient(particle.x, particle.y, 0, particle.x, particle.y, particle.radius);
    gradient.addColorStop(0, `rgba(${red},${green},${blue},${particle.life * .22})`);
    gradient.addColorStop(.45, `rgba(${red},${green},${blue},${particle.life * .1})`);
    gradient.addColorStop(1, `rgba(${red},${green},${blue},0)`);
    context.fillStyle = gradient;
    context.beginPath();
    context.arc(particle.x, particle.y, particle.radius, 0, Math.PI * 2);
    context.fill();
  }

  function update() {
    if (!active) return;
    context.clearRect(0, 0, innerWidth, innerHeight);
    context.globalCompositeOperation = "source-over";
    for (let index = particles.length - 1; index >= 0; index -= 1) {
      const particle = particles[index];
      particle.x += particle.vx;
      particle.y += particle.vy;
      particle.vx *= .965;
      particle.vy *= .965;
      particle.radius *= 1.008;
      particle.life -= particle.decay;
      if (particle.life <= 0) {
        particles.splice(index, 1);
      } else {
        drawParticle(particle);
      }
    }
    frame = requestAnimationFrame(update);
  }

  document.addEventListener("visibilitychange", () => {
    active = !document.hidden;
    if (active) update();
    else cancelAnimationFrame(frame);
  });
  window.addEventListener("resize", resize, { passive: true });
  window.addEventListener("pointermove", move, { passive: true });
  window.addEventListener("pointerdown", splat, { passive: true });
  window.addEventListener("farben-splash", (event) => {
    const detail = event.detail || {};
    emit(detail.x || pointer.x, detail.y || pointer.y, 0, 0, 22, true);
  });
  resize();
  update();
})();
