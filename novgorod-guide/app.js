/* Интерактивная карта «Великий Новгород по расшифровке».
   Зависимости: Leaflet 1.9.4, Leaflet.markercluster 1.5.3, data.js. */
(function () {
  "use strict";

  const data = window.NOVGOROD_GUIDE;
  const loadingEl = document.getElementById("map-loading");

  if (!data || !window.L) {
    if (loadingEl) {
      loadingEl.textContent = "Не удалось загрузить карту или данные. Проверьте файлы рядом с index.html.";
      loadingEl.classList.add("is-error");
    }
    return;
  }

  const { meta, places, routes } = data;
  const themes = meta.themes;
  const theme = (name) => themes[name] || themes.context;
  const placesById = new Map(places.map((place) => [place.id, place]));
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const desktopQuery = window.matchMedia("(min-width: 901px)");

  const state = {
    query: "",
    filter: "all",
    selected: null,
    routeVisible: true,
  };

  const els = {
    places: document.getElementById("places"),
    search: document.getElementById("search"),
    filters: Array.from(document.querySelectorAll(".filter")),
    reset: document.getElementById("reset-button"),
    routeToggle: document.getElementById("route-toggle"),
    fit: document.getElementById("fit-button"),
    count: document.getElementById("result-count"),
    empty: document.getElementById("empty-state"),
    legend: document.querySelector(".map-legend"),
    statPlaces: document.getElementById("stat-places"),
    statRoute: document.getElementById("stat-route"),
    statDistance: document.getElementById("stat-distance"),
    countAll: document.getElementById("count-all"),
    countRoute: document.getElementById("count-route"),
    countContext: document.getElementById("count-context"),
  };

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[char]));
  }

  function normalized(value) {
    return String(value).toLocaleLowerCase("ru").replace(/ё/g, "е");
  }

  function plural(count, one, few, many) {
    const mod100 = count % 100;
    const mod10 = count % 10;
    if (mod100 >= 11 && mod100 <= 19) return many;
    if (mod10 === 1) return one;
    if (mod10 >= 2 && mod10 <= 4) return few;
    return many;
  }

  function matches(place) {
    if (state.filter !== "all" && place.scope !== state.filter) return false;
    const query = normalized(state.query.trim());
    if (!query) return true;
    const haystack = normalized([
      place.name, place.nameLocal, place.kind, place.timecode, place.description, place.quote,
    ].join(" "));
    return query.split(/\s+/).every((word) => haystack.includes(word));
  }

  function cardMarkup(place) {
    const accent = theme(place.theme).color;
    const isRoute = place.scope === "route";
    const indexLabel = isRoute ? String(place.order).padStart(2, "0") : "•";
    const links = place.links.map((link, index) => {
      const label = index === 0 ? "Смотреть в видео" : link.label;
      return `<a class="detail-link" href="${escapeHtml(link.url)}" target="_blank" rel="noopener noreferrer" title="${escapeHtml(label)} — ${escapeHtml(link.timecode)}">
        <span>${escapeHtml(label)}</span><span class="detail-link__time">${escapeHtml(link.timecode)}</span><span aria-hidden="true">↗</span>
      </a>`;
    }).join("");
    const mapUrl = `https://www.openstreetmap.org/?mlat=${place.lat}&mlon=${place.lng}#map=18/${place.lat}/${place.lng}`;

    return `<li class="place-row" data-id="${escapeHtml(place.id)}">
      <article class="place-card" data-theme="${escapeHtml(place.theme)}" data-scope="${escapeHtml(place.scope)}" data-id="${escapeHtml(place.id)}" style="--accent:${escapeHtml(accent)}">
        <button class="place-card__button" type="button" aria-expanded="false" aria-controls="details-${escapeHtml(place.id)}">
          <span class="place-index" aria-hidden="true">${indexLabel}</span>
          <span class="place-main">
            <span class="place-meta"><span>${escapeHtml(place.kind)}</span><span class="place-time">${escapeHtml(place.timecode)}</span></span>
            <span class="place-name">${escapeHtml(place.name)}</span>
            <span class="place-original">${escapeHtml(place.nameLocal)}</span>
            <span class="place-desc">${escapeHtml(place.description)}</span>
          </span>
        </button>
        <div class="place-details" id="details-${escapeHtml(place.id)}" hidden>
          <blockquote class="place-quote">${escapeHtml(place.quote)}</blockquote>
          <div class="details-links">${links}</div>
          <div class="details-foot">
            <span class="details-coords">${place.lat.toFixed(6)}, ${place.lng.toFixed(6)}</span>
            <a href="${mapUrl}" target="_blank" rel="noopener noreferrer">Открыть в OpenStreetMap ↗</a>
          </div>
        </div>
      </article>
    </li>`;
  }

  function renderCards() {
    const sorted = [...places].sort((a, b) => {
      if (a.time !== b.time) return a.time - b.time;
      if (a.scope !== b.scope) return a.scope === "route" ? -1 : 1;
      return (a.order || 999) - (b.order || 999);
    });
    els.places.innerHTML = sorted.map(cardMarkup).join("");
  }

  function setStatText() {
    const routeCount = places.filter((place) => place.scope === "route").length;
    const contextCount = places.length - routeCount;
    els.statPlaces.textContent = String(places.length);
    els.statRoute.textContent = String(routeCount);
    const walkingKm = routes
      .filter((item) => item.kind === "walking")
      .reduce((total, item) => total + item.lengthM, 0) / 1000;
    els.statDistance.textContent = `${walkingKm.toLocaleString("ru-RU", { maximumFractionDigits: 1, minimumFractionDigits: 1 })} км`;
    els.countAll.textContent = String(places.length);
    els.countRoute.textContent = String(routeCount);
    els.countContext.textContent = String(contextCount);
  }

  if (window.matchMedia("(max-width: 700px)").matches) {
    els.legend.removeAttribute("open");
  }
  setStatText();
  renderCards();

  const cards = new Map();
  document.querySelectorAll(".place-card").forEach((card) => {
    const id = card.dataset.id;
    const button = card.querySelector(".place-card__button");
    const details = card.querySelector(".place-details");
    cards.set(id, { card, button, details, row: card.closest(".place-row") });
    button.addEventListener("click", () => selectPlace(id, { fromMap: false }));
  });

  // ————— Leaflet map —————
  const map = L.map("map", {
    zoomControl: false,
    minZoom: 8,
    maxZoom: 19,
    zoomSnap: 0.5,
    attributionControl: true,
  });

  L.control.zoom({ position: "bottomright" }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors',
  }).addTo(map);

  const routeLayers = routes.map((item) => {
    const isBoat = item.kind === "boat";
    const outline = L.polyline(item.coordinates, {
      color: isBoat ? "#edf8fa" : "#fff9eb",
      weight: isBoat ? 9 : 12,
      opacity: isBoat ? 0.82 : 0.94,
      lineCap: "round",
      lineJoin: "round",
      dashArray: isBoat ? "1 8" : null,
      interactive: false,
    });
    const line = L.polyline(item.coordinates, {
      color: isBoat ? "#17657e" : "#243c48",
      weight: isBoat ? 4 : 5,
      opacity: isBoat ? 0.95 : 0.96,
      lineCap: isBoat ? "butt" : "round",
      lineJoin: "round",
      dashArray: isBoat ? "1 8" : null,
      interactive: false,
    });
    return L.layerGroup([outline, line]).addTo(map);
  });

  const routeFocusBounds = L.latLngBounds(
    routes.flatMap((item) => item.coordinates),
  ).pad(0.035);

  function fitRoute(animate) {
    map.fitBounds(routeFocusBounds, {
      animate: Boolean(animate) && !reduceMotion,
      paddingTopLeft: [36, 45],
      paddingBottomRight: [36, 56],
    });
  }

  function markerIcon(place, selected) {
    const isRoute = place.scope === "route";
    const size = isRoute ? 30 : 18;
    const color = theme(place.theme).color;
    const glyph = isRoute ? String(place.order) : "•";
    return L.divIcon({
      className: "bali-div-icon",
      html: `<div class="place-marker ${isRoute ? "is-route" : "is-context"}${selected ? " is-selected" : ""}" style="--marker-color:${color}" aria-hidden="true">${glyph}</div>`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
      popupAnchor: [0, -size / 2 - 2],
    });
  }

  function popupContent(place) {
    const accent = theme(place.theme).color;
    const kicker = place.scope === "route"
      ? `${String(place.order).padStart(2, "0")} · ${theme(place.theme).label}`
      : `Вне маршрута · ${place.kind}`;
    return `<div class="popup-place" style="--popup-accent:${escapeHtml(accent)}">
      <p class="popup-place__kicker">${escapeHtml(kicker)}</p>
      <h3 class="popup-place__title">${escapeHtml(place.name)}</h3>
      <p class="popup-place__desc">${escapeHtml(place.description)}</p>
      <a class="popup-place__link" href="${escapeHtml(place.links[0].url)}" target="_blank" rel="noopener noreferrer">Смотреть в видео <time>${escapeHtml(place.timecode)}</time> <span aria-hidden="true">↗</span></a>
    </div>`;
  }

  const markerRecords = [];
  const markersById = new Map();

  function makeClusterIcon(cluster) {
    const count = cluster.getChildCount();
    const size = count < 10 ? 40 : count < 20 ? 46 : 54;
    const hasRoute = cluster.getAllChildMarkers().some((marker) => marker.options.placeScope === "route");
    return L.divIcon({
      className: "place-cluster",
      html: `<div class="place-cluster__inner ${hasRoute ? "" : "is-context"}">${count}</div>`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
    });
  }

  places.forEach((place) => {
    const marker = L.marker([place.lat, place.lng], {
      icon: markerIcon(place, false),
      title: `${place.name} — ${place.timecode}`,
      alt: `${place.name}, ${place.kind}, ${place.timecode}`,
      keyboard: true,
      riseOnHover: true,
      placeScope: place.scope,
    });
    marker.bindPopup(popupContent(place), {
      className: "place-popup",
      maxWidth: 310,
      minWidth: 235,
      autoPanPadding: [24, 24],
      closeButton: true,
    });
    marker.bindTooltip(`${escapeHtml(place.name)} <span class="tooltip-time">${escapeHtml(place.timecode)}</span>`, {
      direction: "top",
      offset: [0, -(place.scope === "route" ? 15 : 8)],
      opacity: 0.96,
      className: "place-tooltip",
      sticky: false,
    });
    marker.on("click", () => selectPlace(place.id, { fromMap: true }));
    markersById.set(place.id, marker);
    markerRecords.push({ place, marker });
  });

  const clusterGroup = L.markerClusterGroup({
    showCoverageOnHover: false,
    maxClusterRadius: 48,
    spiderfyOnMaxZoom: true,
    zoomToBoundsOnClick: true,
    animate: !reduceMotion,
    iconCreateFunction: makeClusterIcon,
  });
  clusterGroup.addLayers(markerRecords.map((record) => record.marker));
  clusterGroup.addTo(map);

  // ————— Selection, popup and URL hash —————
  function refreshSelection() {
    cards.forEach((record, id) => {
      const selected = id === state.selected;
      record.card.classList.toggle("is-selected", selected);
      record.button.setAttribute("aria-expanded", selected ? "true" : "false");
      record.details.hidden = !selected;
    });
    markerRecords.forEach(({ place, marker }) => {
      marker.setIcon(markerIcon(place, place.id === state.selected));
    });
  }

  function revealMarker(id) {
    const marker = markersById.get(id);
    if (!marker) return;
    if (clusterGroup.hasLayer(marker)) {
      clusterGroup.zoomToShowLayer(marker, () => marker.openPopup());
    } else {
      map.setView(marker.getLatLng(), Math.max(map.getZoom(), 16), { animate: !reduceMotion });
      marker.openPopup();
    }
  }

  function selectPlace(id, options) {
    const opts = options || {};
    if (!id || !placesById.has(id)) {
      state.selected = null;
      map.closePopup();
      refreshSelection();
      if (window.location.hash.startsWith("#place=")) {
        history.replaceState(null, "", window.location.pathname + window.location.search);
      }
      return;
    }

    const changed = state.selected !== id;
    state.selected = id;
    refreshSelection();

    const place = placesById.get(id);
    if (!opts.fromMap && (changed || opts.forceReveal)) {
      revealMarker(id);
    }
    if (opts.fromMap && desktopQuery.matches) {
      const record = cards.get(id);
      if (record) record.row.scrollIntoView({ block: "nearest", behavior: reduceMotion ? "auto" : "smooth" });
    }
    if (window.location.hash !== `#place=${encodeURIComponent(id)}`) {
      history.replaceState(null, "", `#place=${encodeURIComponent(id)}`);
    }
  }

  window.addEventListener("hashchange", () => {
    const match = window.location.hash.match(/^#place=(.+)$/);
    const id = match ? decodeURIComponent(match[1]) : null;
    if (id && placesById.has(id) && id !== state.selected) {
      selectPlace(id, { fromMap: false, forceReveal: true });
    }
  });

  // ————— Search and filters —————
  function updateResultCount(visibleCount) {
    els.count.textContent = `${visibleCount} ${plural(visibleCount, "место", "места", "мест")} из ${places.length}`;
    els.empty.hidden = visibleCount > 0;
    els.reset.hidden = !(state.query.trim() || state.filter !== "all");
  }

  function applyFilters() {
    const visibleIds = new Set();
    cards.forEach((record, id) => {
      const visible = matches(placesById.get(id));
      record.row.hidden = !visible;
      if (visible) visibleIds.add(id);
    });

    const visibleMarkers = markerRecords.filter(({ place }) => visibleIds.has(place.id)).map(({ marker }) => marker);
    clusterGroup.clearLayers();
    clusterGroup.addLayers(visibleMarkers);

    if (state.selected && !visibleIds.has(state.selected)) {
      state.selected = null;
      map.closePopup();
      refreshSelection();
    }

    updateResultCount(visibleMarkers.length);
  }

  els.search.addEventListener("input", () => {
    state.query = els.search.value;
    applyFilters();
  });

  els.filters.forEach((button) => {
    button.addEventListener("click", () => {
      state.filter = button.dataset.filter;
      els.filters.forEach((other) => {
        const active = other === button;
        other.classList.toggle("is-active", active);
        other.setAttribute("aria-pressed", active ? "true" : "false");
      });
      applyFilters();
    });
  });

  els.reset.addEventListener("click", () => {
    state.query = "";
    state.filter = "all";
    els.search.value = "";
    els.filters.forEach((button) => {
      const active = button.dataset.filter === "all";
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
    applyFilters();
    els.search.focus();
  });

  els.routeToggle.addEventListener("change", () => {
    state.routeVisible = els.routeToggle.checked;
    routeLayers.forEach((layer) => {
      if (state.routeVisible) layer.addTo(map);
      else map.removeLayer(layer);
    });
  });

  els.fit.addEventListener("click", () => {
    fitRoute(true);
  });

  fitRoute(false);
  applyFilters();

  // Открыть отмеченное место из ссылки вида index.html#place=ubud.
  const initialMatch = window.location.hash.match(/^#place=(.+)$/);
  if (initialMatch) {
    const initialId = decodeURIComponent(initialMatch[1]);
    if (placesById.has(initialId)) {
      selectPlace(initialId, { fromMap: false, forceReveal: true });
    }
  }

  // Прячем стартовую плашку после инициализации карты.
  window.requestAnimationFrame(() => document.body.classList.add("map-ready"));
  window.setTimeout(() => document.body.classList.add("map-ready"), 1200);

  // Небольшая точка входа для проверки страницы и отладки в консоли.
  window.NovgorodGuideApp = { map, clusterGroup, state, selectPlace, fitRoute };
})();
