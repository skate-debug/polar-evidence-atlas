(() => {
  "use strict";

  // Viewing centers and orientation markers, not sampling coordinates.
  const views = {
    world: {center: [120, 21], accent: "#91f4e6", markers: [[114, 16, "region_scs"], [52, 76, "region_arctic"]]},
    arctic: {center: [10, 68], pole: "Arctic", accent: "#b1e5ff", markers: [[9, 82, "region_arctic"]]},
    antarctic: {center: [-37, -67], pole: "Antarctic", accent: "#c6b8ff", markers: [[-15, -82, "region_antarctic"]]},
    scs: {center: [114, 19], collection: "scs-cold-seeps", accent: "#91f4e6", markers: [[114, 16, "region_scs"]]},
    global: {center: [-70, 21], collection: "global-cold-seeps", accent: "#fad396", markers: [[-90, 25, "map_gulf"], [-86, 8, "map_costa_rica"], [-129, 43, "map_ne_pacific"]]},
  };
  const rad = Math.PI / 180;
  const tau = 2 * Math.PI;
  function coordinate(lon, lat) {
    const a = lon * rad;
    const b = lat * rad;
    return [Math.cos(b) * Math.sin(a), Math.sin(b), Math.cos(b) * Math.cos(a)];
  }

  function landPoints([width, height, blocks]) {
    const mask = atob(blocks.join(""));
    const points = [];
    for (let lat = -89; lat < 90; lat += 1.45) {
      const count = Math.max(8, Math.round(248 * Math.cos(lat * rad)));
      for (let i = 0; i < count; i++) {
        const lon = -180 + (i + .5) * (360 / count);
        const cell = Math.floor((lat + 90) * height / 180) * width + Math.floor((lon + 180) * width / 360);
        if (mask.charCodeAt(cell >> 3) & (1 << (cell & 7))) points.push(coordinate(lon, lat));
      }
    }
    return points;
  }

  window.mountAtlasGlobe = function mountAtlasGlobe({mask, translate, countFor, openView}) {
    const globe = document.getElementById("atlasGlobe");
    const canvas = document.getElementById("atlasGlobeCanvas");
    const buttons = [...globe.querySelectorAll("[data-atlas-region]")];
    const caption = document.getElementById("globeRegionCaption");
    const name = document.getElementById("globeRegionName");
    const open = document.getElementById("globeOpen");
    const ctx = canvas.getContext("2d");
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let selected = "world";
    let angles = [...views.world.center];
    let width = 0, height = 0, frame = 0;
    const points = ctx ? landPoints(mask) : [];
    const grid = [
      ...Array.from({length: 11}, (_, i) => Array.from({length: 181}, (_, j) => coordinate(j * 2 - 180, i * 15 - 75))),
      ...Array.from({length: 24}, (_, i) => Array.from({length: 91}, (_, j) => coordinate(i * 15 - 180, j * 2 - 90))),
    ];

    function draw() {
      if (!ctx || !width || !height) return;
      const x = width * .51, y = height * .49;
      const size = Math.min(width * .443, height * .446);
      const cLon = Math.cos(angles[0] * rad), sLon = Math.sin(angles[0] * rad);
      const cLat = Math.cos(angles[1] * rad), sLat = Math.sin(angles[1] * rad);
      const project = ([vx, vy, vz]) => {
        const back = vx * sLon + vz * cLon;
        return [x + size * (vx * cLon - vz * sLon), y - size * (vy * cLat - back * sLat), vy * sLat + back * cLat];
      };
      ctx.clearRect(0, 0, width, height);
      const haze = ctx.createRadialGradient(x, y, size * .64, x, y, size * 1.4);
      haze.addColorStop(0, "#558cff27");
      haze.addColorStop(.56, "#65bcff22");
      haze.addColorStop(1, "#269aff00");
      ctx.fillStyle = haze;
      ctx.fillRect(0, 0, width, height);

      // Faint, stationary framing gives the globe depth without a loading video.
      ctx.strokeStyle = "#a3ceff28";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.ellipse(x, y, size * 1.11, size * 1.11, 0, 0, tau);
      ctx.stroke();
      ctx.strokeStyle = "#a3ceff14";
      ctx.beginPath();
      ctx.ellipse(x, y, size * 1.21, size * 1.21, 0, 0, tau);
      ctx.stroke();
      for (let i = 0; i < 78; i++) {
        const px = width * ((i * .618033 + .071) % 1);
        const py = height * ((i * .754877 + .43) % 1);
        if (Math.hypot(px - x, py - y) < size * 1.04) continue;
        ctx.fillStyle = i % 7 === 0 ? "#cfe5ff6b" : "#bdd9ff24";
        ctx.fillRect(px, py, i % 7 === 0 ? 1.8 : 1, i % 7 === 0 ? 1.8 : 1);
      }

      ctx.save();
      ctx.beginPath();
      ctx.arc(x, y, size, 0, tau);
      ctx.clip();
      const water = ctx.createRadialGradient(x - size * .42, y - size * .48, 0, x + size * .22, y + size * .16, size * 1.32);
      water.addColorStop(0, "#285377");
      water.addColorStop(.53, "#102b45");
      water.addColorStop(1, "#071524");
      ctx.fillStyle = water;
      ctx.fillRect(x - size, y - size, size * 2, size * 2);
      ctx.strokeStyle = "#9acefe22";
      ctx.lineWidth = .75;
      ctx.beginPath();
      grid.forEach(line => {
        let visible = false;
        line.forEach(point => {
          const [a, b, z] = project(point);
          if (z > 0) {
            if (visible) ctx.lineTo(a, b);
            else ctx.moveTo(a, b);
          }
          visible = z > 0;
        });
      });
      ctx.stroke();

      // Batching projected dots by depth avoids thousands of color changes per frame.
      const layers = [[], [], [], [], []];
      points.forEach(point => {
        const [a, b, depth] = project(point);
        if (depth <= 0) return;
        const light = Math.min(.999, .08 + depth * .53 + Math.max(0, (y - b) / size) * .27 + Math.max(0, (x - a) / size) * .12);
        layers[Math.floor(light * layers.length)].push([a, b]);
      });
      layers.forEach((layer, i) => {
        ctx.fillStyle = ["#5996c074", "#64b5e390", "#74cee5b6", "#9adeeaca", "#aef2eadd"][i];
        const half = Math.max(.5, size / 255) * (.72 + i * .145);
        ctx.beginPath();
        layer.forEach(([a, b]) => {
          ctx.moveTo(a + half, b);
          ctx.arc(a, b, half, 0, tau);
        });
        ctx.fill();
      });
      const limb = ctx.createRadialGradient(x, y, size * .82, x, y, size);
      limb.addColorStop(0, "#7fcaff00");
      limb.addColorStop(.85, "#7fcaff25");
      limb.addColorStop(1, "#97d6ffc2");
      ctx.fillStyle = limb;
      ctx.fillRect(x - size, y - size, size * 2, size * 2);
      ctx.restore();

      ctx.strokeStyle = "#b7e5ff8a";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(x, y, size, 0, tau);
      ctx.stroke();
      const view = views[selected];
      view.markers.forEach(([lon, lat, key]) => {
        const [a, b, depth] = project(coordinate(lon, lat));
        if (depth < .14) return;
        const color = view.accent;
        const span = Math.min(22, size * .105);
        ctx.beginPath();
        ctx.strokeStyle = color + "75";
        ctx.fillStyle = color + "19";
        ctx.arc(a, b, span, 0, tau);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(a, b, 3, 0, tau);
        ctx.fill();
        ctx.font = `600 ${width < 460 ? 12 : 13}px -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif`;
        const label = translate(key);
        const labelWidth = ctx.measureText(label).width + 18;
        const preferredX = a + span + labelWidth + 12 <= width ? a + span + 7 : a - span - 7 - labelWidth;
        const labelX = Math.max(4, Math.min(width - labelWidth - 4, preferredX));
        const labelY = Math.max(3, Math.min(height - 27, b - 12));
        ctx.fillStyle = "#08192bec";
        ctx.strokeStyle = color + "68";
        ctx.beginPath();
        if (ctx.roundRect) ctx.roundRect(labelX, labelY, labelWidth, 24, 6);
        else ctx.rect(labelX, labelY, labelWidth, 24);
        ctx.fill();
        ctx.stroke();
        ctx.textBaseline = "middle";
        ctx.fillStyle = color;
        ctx.fillText(label, labelX + 9, labelY + 12.5);
      });
    }

    function measure() {
      if (!ctx) return;
      const bounds = canvas.getBoundingClientRect();
      if (!bounds.width || !bounds.height) return;
      width = bounds.width;
      height = bounds.height;
      const ratio = Math.min(2, devicePixelRatio || 1);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      draw();
    }

    function localize() {
      const view = views[selected];
      name.textContent = translate("region_" + selected);
      caption.textContent = translate("globe_scope", {count: countFor(view)});
      const params = new URLSearchParams();
      if (view.collection) params.set("collection", view.collection);
      if (view.pole) params.set("pole", view.pole);
      const explicitLanguage = new URLSearchParams(location.search).get("lang");
      if (explicitLanguage) params.set("lang", document.documentElement.lang);
      open.href = (params.size ? "?" + params : location.pathname) + "#explorer";
      draw();
    }

    function setView(id, {animate = true} = {}) {
      if (!Object.hasOwn(views, id)) return;
      selected = id;
      globe.dataset.region = id;
      buttons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.atlasRegion === id)));
      cancelAnimationFrame(frame);
      const end = views[id].center;
      if (!ctx || !animate || reduced.matches || document.hidden) {
        angles = [...end];
        localize();
        return;
      }
      localize();
      const start = [...angles];
      const dx = ((end[0] - start[0] + 540) % 360) - 180;
      const dy = end[1] - start[1];
      const startTime = performance.now();
      const rotate = now => {
        const step = Math.min(1, (now - startTime) / 690);
        const eased = 1 - (1 - step) ** 3;
        angles = step === 1 ? [...end] : [start[0] + dx * eased, start[1] + dy * eased];
        draw();
        if (step < 1) frame = requestAnimationFrame(rotate);
      };
      frame = requestAnimationFrame(rotate);
    }

    buttons.forEach(button => button.addEventListener("click", () => setView(button.dataset.atlasRegion)));
    open.addEventListener("click", event => {
      if (event.button !== 0 || event.shiftKey || event.metaKey || event.ctrlKey || event.altKey) return;
      event.preventDefault();
      openView(views[selected]);
    });
    if (typeof ResizeObserver === "function") new ResizeObserver(measure).observe(canvas.parentElement);
    else addEventListener("resize", measure);
    reduced.addEventListener?.("change", () => { if (reduced.matches) setView(selected, {animate: false}); });
    measure();
    localize();
    return {localize, setView};
  };
})();
