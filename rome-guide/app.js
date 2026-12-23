/* Интерактивная карта «Рим по расшифровке».
   Зависимости: Leaflet 1.9.4, Leaflet.markercluster 1.5.3, data.js. */
(function () {
  "use strict";

  const data = window.ROME_GUIDE;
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
  const videos = meta.videos;
  const videosById = new Map(videos.map((video) => [video.id, video]));
  const theme = (name) => themes[name] || themes.context;
  const placesById = new Map(places.map((place) => [place.id, place]));
  // Old duplicated cards from the two-video version keep working as deep links.
  const legacyAliases = new Map([
    ["v2-altare-della-patria", "altare-della-patria"],
    ["v2-campidoglio", "campidoglio"],
    ["v2-fontana-della-barcaccia", "fontana-della-barcaccia"],
    ["v2-fontana-di-trevi", "fontana-di-trevi"],
    ["v2-palazzo-bonaparte", "palazzo-bonaparte"],
    ["v2-palazzo-poli", "palazzo-poli"],
    ["v2-palazzo-propaganda-fide", "palazzo-propaganda-fide"],
    ["v2-piazza-di-spagna", "piazza-di-spagna"],
    ["v2-piazza-venezia", "piazza-venezia"],
    ["v2-sant-andrea-delle-fratte", "sant-andrea-delle-fratte"],
    ["v2-scalinata-trinita-dei-monti", "scalinata-trinita-dei-monti"],
    ["v2-trastevere", "trastevere"],
    ["v2-via-del-corso", "via-del-corso"],
  ]);
  const placeIdFromHash = (rawId) => placesById.has(rawId) ? rawId : (legacyAliases.get(rawId) || null);
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const desktopQuery = window.matchMedia("(min-width: 901px)");

  const state = {
    video: "all",
    query: "",
    filter: "all",
    selected: null,
    routeVisible: true,
  };

  const els = {
    places: document.getElementById("places"),
    search: document.getElementById("search"),
    videoSwitcher: document.getElementById("video-switcher"),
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
    listTitle: document.getElementById("list-title"),
    mapCaption: document.getElementById("map-caption"),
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

  function videosForPlace(place) {
    return [...new Set(place.sources.map((source) => source.video))];
  }

  function primarySource(place) {
    return place.sources.find((source) => source.primary) || place.sources[0];
  }

  // For "all" we show the primary (earliest substantial) source; with a video
  // filter we show exactly that video's description, quote and timecode.
  function sourceFor(place) {
    if (state.video === "all") return primarySource(place);
    return place.sources.find((source) => source.video === state.video) || null;
  }

  function scopeFor(place) {
    if (state.video === "all") {
      return place.sources.some((source) => source.scope === "route") ? "route" : "context";
    }
    const source = sourceFor(place);
    return source ? source.scope : null;
  }

  function matches(place) {
    const source = sourceFor(place);
    if (!source) return false;
    if (state.filter !== "all" && scopeFor(place) !== state.filter) return false;
    const query = normalized(state.query.trim());
    if (!query) return true;
    const haystack = normalized([
      place.name, place.nameIt, place.kind,
      ...place.sources.flatMap((item) => [
        item.description, item.quote, item.timecode,
        videosById.get(item.video).switchLabel,
      ]),
    ].join(" "));
    return query.split(/\s+/).every((word) => haystack.includes(word));
  }

  function activePlaces() {
    return places.filter((place) => sourceFor(place));
  }

  function routesForCurrentVideo() {
    return state.video === "all" ? routes : routes.filter((route) => route.video === state.video);
  }

  function detailLinksMarkup(place, active) {
    const links = [];
    place.sources.forEach((source) => {
      const video = videosById.get(source.video);
      const primaryLink = source.links[0] || {
        url: source.url, timecode: source.timecode, label: "Фрагмент видео",
      };
      links.push(`<a class="detail-link detail-link--source${source === active ? " is-current" : ""}" href="${escapeHtml(primaryLink.url)}" target="_blank" rel="noopener noreferrer" style="--link-color:${escapeHtml(video.color)}" title="Выпуск ${escapeHtml(video.mark)}: ${escapeHtml(video.title)} — ${escapeHtml(source.timecode)}">
        <span class="detail-link__mark">${escapeHtml(video.mark)}</span><span>Выпуск ${escapeHtml(video.mark)}</span><span class="detail-link__time">${escapeHtml(source.timecode)}</span><span aria-hidden="true">↗</span>
      </a>`);
      source.links.slice(1).forEach((link) => {
        links.push(`<a class="detail-link detail-link--extra" href="${escapeHtml(link.url)}" target="_blank" rel="noopener noreferrer" style="--link-color:${escapeHtml(video.color)}" title="Выпуск ${escapeHtml(video.mark)}: ${escapeHtml(link.label)} — ${escapeHtml(link.timecode)}">
          <span class="detail-link__mark">${escapeHtml(video.mark)}</span><span>${escapeHtml(link.label)}</span><span class="detail-link__time">${escapeHtml(link.timecode)}</span><span aria-hidden="true">↗</span>
        </a>`);
      });
    });
    return links.join("");
  }

  function cardMarkup(place) {
    const source = sourceFor(place);
    const video = videosById.get(source.video);
    const accent = theme(place.theme).color;
    const isNumbered = source.scope === "route";
    const indexLabel = isNumbered ? String(source.order).padStart(2, "0") : "•";
    const marks = place.sources.map((item) => {
      const itemVideo = videosById.get(item.video);
      return `<span class="place-video-mark" style="--video-color:${escapeHtml(itemVideo.color)}" title="Выпуск ${escapeHtml(itemVideo.mark)}: ${escapeHtml(itemVideo.title)}">${escapeHtml(itemVideo.mark)}</span>`;
    }).join("");
    const multiNote = place.sources.length > 1
      ? `<p class="details-source-label">Это место встречается в ${place.sources.length} выпусках — ссылки на каждый источник отдельные.</p>`
      : "";
    const links = detailLinksMarkup(place, source);
    const mapUrl = `https://www.openstreetmap.org/?mlat=${place.lat}&mlon=${place.lng}#map=18/${place.lat}/${place.lng}`;

    return `<li class="place-row" data-id="${escapeHtml(place.id)}">
      <article class="place-card" data-theme="${escapeHtml(place.theme)}" data-scope="${escapeHtml(scopeFor(place))}" data-video="${escapeHtml(source.video)}" data-id="${escapeHtml(place.id)}" style="--accent:${escapeHtml(accent)};--video-color:${escapeHtml(video.color)}">
        <button class="place-card__button" type="button" aria-expanded="false" aria-controls="details-${escapeHtml(place.id)}">
          <span class="place-index" aria-hidden="true">${indexLabel}</span>
          <span class="place-main">
            <span class="place-meta"><span class="place-video-marks">${marks}</span><span>${escapeHtml(place.kind)}</span><span class="place-time">${escapeHtml(source.timecode)}</span></span>
            <span class="place-name">${escapeHtml(place.name)}</span>
            <span class="place-original">${escapeHtml(place.nameIt)}</span>
            <span class="place-desc">${escapeHtml(source.description)}</span>
          </span>
        </button>
        <div class="place-details" id="details-${escapeHtml(place.id)}" hidden>
          <blockquote class="place-quote">${escapeHtml(source.quote)}</blockquote>
          ${multiNote}
          <div class="details-links">${links}</div>
          <div class="details-foot">
            <span class="details-coords">${place.lat.toFixed(6)}, ${place.lng.toFixed(6)}</span>
            <a href="${mapUrl}" target="_blank" rel="noopener noreferrer">Открыть в OpenStreetMap ↗</a>
          </div>
        </div>
      </article>
    </li>`;
  }

  let cards = new Map();

  function bindCards() {
    cards = new Map();
    document.querySelectorAll(".place-card").forEach((card) => {
      const id = card.dataset.id;
      const button = card.querySelector(".place-card__button");
      const details = card.querySelector(".place-details");
      cards.set(id, { card, button, details, row: card.closest(".place-row") });
      button.addEventListener("click", () => selectPlace(id, { fromMap: false }));
    });
  }

  function renderCards() {
    const sorted = activePlaces().sort((a, b) => {
      const sa = sourceFor(a);
      const sb = sourceFor(b);
      const videoA = videosById.get(sa.video);
      const videoB = videosById.get(sb.video);
      if (videoA.order !== videoB.order) return videoA.order - videoB.order;
      if (sa.time !== sb.time) return sa.time - sb.time;
      return (sa.order || 999) - (sb.order || 999);
    });
    els.places.innerHTML = sorted.map(cardMarkup).join("");
    bindCards();
  }

  function renderVideoSwitcher() {
    const options = [
      { id: "all", label: "Все", title: "Показать места из всех выпусков" },
      ...videos.map((video) => ({
        id: video.id, label: video.switchLabel,
        title: `${video.title} · ${video.published}`, color: video.color,
      })),
    ];
    els.videoSwitcher.innerHTML = options.map((option) => {
      const count = option.id === "all"
        ? places.length
        : places.filter((place) => place.sources.some((source) => source.video === option.id)).length;
      const dot = option.color
        ? `<span class="video-option__dot" style="background:${escapeHtml(option.color)}" aria-hidden="true"></span>`
        : "";
      return `<button class="video-option" type="button" data-video="${escapeHtml(option.id)}" aria-pressed="false" title="${escapeHtml(option.title)}">
        ${dot}<span class="video-option__label">${escapeHtml(option.label)}</span><span class="video-option__count">${count}</span>
      </button>`;
    }).join("");
    return Array.from(els.videoSwitcher.querySelectorAll(".video-option"));
  }

  const videoButtons = renderVideoSwitcher();
  if (window.matchMedia("(max-width: 700px)").matches) {
    els.legend.removeAttribute("open");
  }
  setStatText();

  // ————— Leaflet map —————
  const map = L.map("map", {
    zoomControl: false,
    minZoom: 11,
    maxZoom: 19,
    zoomSnap: 0.5,
    attributionControl: true,
  });

  L.control.zoom({ position: "bottomright" }).addTo(map);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors',
  }).addTo(map);

  const routeLayers = routes.map((route) => {
    const video = videosById.get(route.video);
    const outline = L.polyline(route.coordinates, {
      color: "#fff9eb",
      weight: 12,
      opacity: 0.94,
      lineCap: "round",
      lineJoin: "round",
      interactive: false,
    });
    const line = L.polyline(route.coordinates, {
      color: video.color,
      weight: 5,
      opacity: 0.96,
      lineCap: "round",
      lineJoin: "round",
      interactive: false,
    });
    return { route, layer: L.layerGroup([outline, line]) };
  });

  function fitRoutes(animate) {
    const active = routesForCurrentVideo();
    const points = active.flatMap((route) => route.coordinates);
    if (!points.length) return;
    map.fitBounds(L.latLngBounds(points).pad(0.025), {
      animate: Boolean(animate) && !reduceMotion,
      paddingTopLeft: [36, 45],
      paddingBottomRight: [36, 56],
    });
  }

  function refreshRoutes() {
    routeLayers.forEach(({ route, layer }) => {
      const visible = state.routeVisible && (state.video === "all" || route.video === state.video);
      if (visible && !map.hasLayer(layer)) layer.addTo(map);
      if (!visible && map.hasLayer(layer)) map.removeLayer(layer);
    });
  }

  function markerIcon(place, selected) {
    const source = sourceFor(place);
    const video = videosById.get(source.video);
    const isNumbered = source.scope === "route";
    const size = isNumbered ? 30 : 18;
    const color = theme(place.theme).color;
    const glyph = isNumbered ? String(source.order) : "•";
    return L.divIcon({
      className: "rome-div-icon",
      html: `<div class="place-marker ${isNumbered ? "is-route" : "is-context"} is-video-${escapeHtml(video.id)}${selected ? " is-selected" : ""}" style="--marker-color:${color};--video-color:${escapeHtml(video.color)}" aria-hidden="true">${glyph}</div>`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
      popupAnchor: [0, -size / 2 - 2],
    });
  }

  function popupContent(place) {
    const source = sourceFor(place);
    const video = videosById.get(source.video);
    const accent = theme(place.theme).color;
    const kicker = source.scope === "route"
      ? `${video.mark} · ${String(source.order).padStart(2, "0")} · ${theme(place.theme).label}`
      : `${video.mark} · ${place.kind}`;
    const sourceLinks = place.sources.map((item) => {
      const itemVideo = videosById.get(item.video);
      return `<a class="popup-source-link${item === source ? " is-current" : ""}" href="${escapeHtml((item.links[0] || { url: item.url }).url)}" target="_blank" rel="noopener noreferrer" style="--source-color:${escapeHtml(itemVideo.color)}" title="Выпуск ${escapeHtml(itemVideo.mark)} — ${escapeHtml(itemVideo.title)}">
        <span class="popup-source-link__mark">${escapeHtml(itemVideo.mark)}</span><span>${escapeHtml(itemVideo.switchLabel)}</span><time>${escapeHtml(item.timecode)}</time><span aria-hidden="true">↗</span>
      </a>`;
    }).join("");
    return `<div class="popup-place" style="--popup-accent:${escapeHtml(accent)};--video-color:${escapeHtml(video.color)}">
      <p class="popup-place__kicker">${escapeHtml(kicker)}</p>
      <h3 class="popup-place__title">${escapeHtml(place.name)}</h3>
      <p class="popup-place__desc">${escapeHtml(source.description)}</p>
      <p class="popup-place__sources-label">${place.sources.length > 1 ? "Источники этой локации" : "Источник"}</p>
      <div class="popup-place__sources">${sourceLinks}</div>
    </div>`;
  }

  const markerRecords = [];
  const markersById = new Map();

  function makeClusterIcon(cluster) {
    const count = cluster.getChildCount();
    const size = count < 10 ? 40 : count < 20 ? 46 : 54;
    const children = cluster.getAllChildMarkers();
    const hasRoute = children.some((marker) => marker.options.placeScope === "route");
    const allVideos = new Set(children.flatMap((marker) => marker.options.placeVideos || []));
    const onlyVideo = allVideos.size === 1 ? [...allVideos][0] : null;
    return L.divIcon({
      className: "place-cluster",
      html: `<div class="place-cluster__inner ${hasRoute ? "" : "is-context"}${onlyVideo ? " is-video-" + escapeHtml(onlyVideo) : ""}">${count}</div>`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
    });
  }

  places.forEach((place) => {
    const source = sourceFor(place) || primarySource(place);
    const marks = videosForPlace(place).map((id) => videosById.get(id).mark).join(", ");
    const marker = L.marker([place.lat, place.lng], {
      icon: markerIcon(place, false),
      title: `${place.name} — ${source.timecode} (выпуски ${marks})`,
      alt: `${place.name}, ${place.kind}, выпуски ${marks}`,
      keyboard: true,
      riseOnHover: true,
      placeScope: place.sources.some((item) => item.scope === "route") ? "route" : "context",
      placeVideos: videosForPlace(place),
    });
    marker.bindPopup(popupContent(place), {
      className: "place-popup", maxWidth: 325, minWidth: 255,
      autoPanPadding: [24, 24], closeButton: true,
    });
    marker.bindTooltip(`${escapeHtml(place.name)} <span class="tooltip-time">${escapeHtml(source.timecode)}</span>`, {
      direction: "top", offset: [0, -(source.scope === "route" ? 15 : 8)],
      opacity: 0.96, className: "place-tooltip", sticky: false,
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
      const source = sourceFor(place);
      // A place without a source in the selected video stays out of the
      // cluster until "Все" or its own video is chosen again.
      if (!source) return;
      marker.setIcon(markerIcon(place, place.id === state.selected));
      marker.setPopupContent(popupContent(place));
      marker.options.placeScope = source.scope;
      const marks = videosForPlace(place).map((id) => videosById.get(id).mark).join(", ");
      marker.options.title = `${place.name} — ${source.timecode} (выпуски ${marks})`;
      marker.setTooltipContent(`${escapeHtml(place.name)} <span class="tooltip-time">${escapeHtml(source.timecode)}</span>`);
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

    if (!opts.fromMap && (changed || opts.forceReveal)) revealMarker(id);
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
    const id = match ? placeIdFromHash(decodeURIComponent(match[1])) : null;
    if (id && placesById.has(id) && id !== state.selected) {
      const place = placesById.get(id);
      if (state.video !== "all" && !sourceFor(place)) setVideo("all", { keepHash: true });
      selectPlace(id, { fromMap: false, forceReveal: true });
    }
  });

  // ————— Video context, search and filters —————
  function setStatText() {
    const active = activePlaces();
    const activeRoutes = routesForCurrentVideo();
    const inFocus = active.filter((place) => scopeFor(place) === "route").length;
    const contexts = active.length - inFocus;
    const distance = activeRoutes.reduce((sum, route) => sum + route.lengthM, 0) / 1000;

    els.statPlaces.textContent = String(active.length);
    els.statRoute.textContent = String(inFocus);
    els.statDistance.textContent = `${distance.toLocaleString("ru-RU", { maximumFractionDigits: 1, minimumFractionDigits: 1 })} км`;
    els.countAll.textContent = String(active.length);
    els.countRoute.textContent = String(inFocus);
    els.countContext.textContent = String(contexts);

    const video = state.video === "all" ? null : videosById.get(state.video);
    els.listTitle.textContent = video ? `${video.shortTitle} · ${video.year}` : "Места из всех выпусков";
    const countText = `${active.length} ${plural(active.length, "место", "места", "мест")}`;
    if (video) {
      els.mapCaption.innerHTML = `<span>${escapeHtml(video.shortTitle)}</span> ${countText} <span class="map-caption__dot">·</span> ${activeRoutes.length} ${plural(activeRoutes.length, "маршрут", "маршрута", "маршрутов")}`;
    } else {
      els.mapCaption.innerHTML = `<span>Три выпуска</span> ${countText} <span class="map-caption__dot">·</span> ≈${distance.toLocaleString("ru-RU", { maximumFractionDigits: 1, minimumFractionDigits: 1 })} км маршрутов`;
    }
  }

  function updateVideoButtons() {
    videoButtons.forEach((button) => {
      const active = button.dataset.video === state.video;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-pressed", active ? "true" : "false");
    });
  }

  function updateResultCount(visibleCount, activeCount) {
    els.count.textContent = `${visibleCount} ${plural(visibleCount, "место", "места", "мест")} из ${activeCount}`;
    els.empty.hidden = visibleCount > 0;
    els.reset.hidden = !(state.query.trim() || state.filter !== "all");
  }

  function applyFilters() {
    const active = activePlaces();
    const visibleIds = new Set();
    cards.forEach((record, id) => {
      const visible = matches(placesById.get(id));
      record.row.hidden = !visible;
      if (visible) visibleIds.add(id);
    });

    clusterGroup.clearLayers();
    clusterGroup.addLayers(
      markerRecords.filter(({ place }) => visibleIds.has(place.id)).map(({ marker }) => marker),
    );

    if (state.selected && !visibleIds.has(state.selected)) {
      state.selected = null;
      map.closePopup();
      refreshSelection();
      if (window.location.hash.startsWith("#place=")) {
        history.replaceState(null, "", window.location.pathname + window.location.search);
      }
    }
    updateResultCount(visibleIds.size, active.length);
  }

  function setVideo(videoId, options) {
    const opts = options || {};
    if (videoId !== "all" && !videosById.has(videoId)) return;
    if (state.video === videoId) return;
    if (state.selected) selectPlace(null);
    state.video = videoId;
    updateVideoButtons();
    renderCards();
    setStatText();
    refreshSelection();
    applyFilters();
    refreshRoutes();
    if (!opts.keepHash) fitRoutes(true);
  }

  videoButtons.forEach((button) => {
    button.addEventListener("click", () => setVideo(button.dataset.video));
  });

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
    refreshRoutes();
  });

  els.fit.addEventListener("click", () => {
    fitRoutes(true);
  });

  // Initial state.
  updateVideoButtons();
  renderCards();
  setStatText();
  applyFilters();
  refreshRoutes();
  refreshSelection();
  fitRoutes(false);

  // Открыть отмеченное место из ссылки вида index.html#place=fontana-di-trevi.
  const initialMatch = window.location.hash.match(/^#place=(.+)$/);
  if (initialMatch) {
    const initialId = placeIdFromHash(decodeURIComponent(initialMatch[1]));
    if (initialId) {
      const place = placesById.get(initialId);
      if (state.video !== "all" && !sourceFor(place)) {
        state.video = "all";
        updateVideoButtons();
        renderCards();
        setStatText();
        applyFilters();
        refreshRoutes();
      }
      selectPlace(initialId, { fromMap: false, forceReveal: true });
    }
  }

  window.requestAnimationFrame(() => document.body.classList.add("map-ready"));
  window.setTimeout(() => document.body.classList.add("map-ready"), 1200);
  const mapLocation = window.TripmapLocate
    ? window.TripmapLocate.setup(map, { reduceMotion })
    : null;
  window.RomeGuideApp = { map, clusterGroup, state, selectPlace, fitRoutes, setVideo, locate: mapLocation };
})();
