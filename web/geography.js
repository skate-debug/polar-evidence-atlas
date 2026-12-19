(() => {
  "use strict";

  // Viewing centers and orientation markers, not sampling coordinates.
  const views = {
    world: {center: [120, 21], markers: [[114, 16, "region_scs"], [52, 76, "region_arctic"]]},
    arctic: {center: [10, 68], pole: "Arctic", markers: [[9, 82, "region_arctic"]]},
    antarctic: {center: [-37, -67], pole: "Antarctic", markers: [[-15, -82, "region_antarctic"]]},
    scs: {center: [114, 19], collection: "scs-cold-seeps", markers: [[114, 16, "region_scs"]]},
    global: {center: [-70, 21], collection: "global-cold-seeps", markers: [[-90, 25, "map_gulf"], [-86, 8, "map_costa_rica"], [-129, 43, "map_ne_pacific"]]},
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

  window.mountAtlasGlobe = function mountAtlasGlobe({mask, translate, countFor, openView, viewChanged}) {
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

    // Colours come from the stylesheet so the globe matches the page's light or dark scheme.
    function palette() {
      const style = getComputedStyle(globe);
      const read = (name, fallback) => style.getPropertyValue(name).trim() || fallback;
      return {
        ocean: read("--globe-ocean", "#ebe8df"), grid: read("--globe-grid", "rgba(28,36,39,.08)"),
        rim: read("--globe-rim", "rgba(28,36,39,.4)"), land: read("--globe-land", "#2d3a3f"),
        marker: read("--globe-marker", "#ad4a2c"), label: read("--globe-label", "#1c2427"),
        halo: read("--globe-halo", "#f7f6f2"),
      };
    }

    function draw() {
      if (!ctx || !width || !height) return;
      const colors = palette();
      const x = width * .5, y = height * .5;
      const size = Math.min(width * .44, height * .46);
      const cLon = Math.cos(angles[0] * rad), sLon = Math.sin(angles[0] * rad);
      const cLat = Math.cos(angles[1] * rad), sLat = Math.sin(angles[1] * rad);
      const project = ([vx, vy, vz]) => {
        const back = vx * sLon + vz * cLon;
        return [x + size * (vx * cLon - vz * sLon), y - size * (vy * cLat - back * sLat), vy * sLat + back * cLat];
      };
      ctx.clearRect(0, 0, width, height);

      ctx.save();
      ctx.beginPath();
      ctx.arc(x, y, size, 0, tau);
      ctx.clip();
      ctx.fillStyle = colors.ocean;
      ctx.fillRect(x - size, y - size, size * 2, size * 2);
      ctx.strokeStyle = colors.grid;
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

      // Land is printed as dots in one ink; nearer dots are a little darker and larger.
      const layers = [[], [], [], [], []];
      points.forEach(point => {
        const [a, b, depth] = project(point);
        if (depth <= 0) return;
        layers[Math.min(layers.length - 1, Math.floor(depth * layers.length))].push([a, b]);
      });
      ctx.fillStyle = colors.land;
      layers.forEach((layer, i) => {
        ctx.globalAlpha = .3 + i * .16;
        const half = Math.max(.5, size / 255) * (.7 + i * .12);
        ctx.beginPath();
        layer.forEach(([a, b]) => {
          ctx.moveTo(a + half, b);
          ctx.arc(a, b, half, 0, tau);
        });
        ctx.fill();
      });
      ctx.globalAlpha = 1;
      ctx.restore();

      ctx.strokeStyle = colors.rim;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.arc(x, y, size, 0, tau);
      ctx.stroke();

      const view = views[selected];
      ctx.font = `500 ${width < 460 ? 12 : 13}px -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, "PingFang SC", sans-serif`;
      ctx.textBaseline = "middle";
      ctx.lineJoin = "round";
      view.markers.forEach(([lon, lat, key]) => {
        const [a, b, depth] = project(coordinate(lon, lat));
        if (depth < .14) return;
        ctx.strokeStyle = colors.marker;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.arc(a, b, 8, 0, tau);
        ctx.stroke();
        ctx.fillStyle = colors.marker;
        ctx.beginPath();
        ctx.arc(a, b, 3, 0, tau);
        ctx.fill();
        const label = translate(key);
        const labelWidth = ctx.measureText(label).width;
        const right = a + 14 + labelWidth <= width - 4;
        const labelX = right ? a + 14 : Math.max(4, a - 14 - labelWidth);
        const labelY = Math.max(10, Math.min(height - 10, b));
        ctx.strokeStyle = colors.halo;
        ctx.lineWidth = 4;
        ctx.strokeText(label, labelX, labelY);
        ctx.fillStyle = colors.label;
        ctx.fillText(label, labelX, labelY);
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
      viewChanged?.(selected);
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
    if (typeof MutationObserver === "function") {
      new MutationObserver(draw).observe(document.documentElement, {attributes: true, attributeFilter: ["data-scheme"]});
    }
    measure();
    localize();
    return {localize, setView};
  };
})();
