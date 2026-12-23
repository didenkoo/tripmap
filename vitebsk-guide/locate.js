/* Текущее местоположение на картах Tripmap.
   Geolocation API браузера: сайт не сохраняет полученные координаты. */
(function () {
  "use strict";

  const MESSAGES = {
    locating: "Определяем ваше местоположение…",
    denied: "Доступ к геолокации запрещён. Разрешите его в настройках браузера и попробуйте снова.",
    unavailable: "Не удалось определить местоположение. Проверьте, что служба геолокации включена.",
    timeout: "Не удалось определить местоположение: истекло время ожидания. Попробуйте ещё раз.",
    unsupported: "Браузер не поддерживает определение местоположения.",
    insecure: "Определение местоположения доступно только по HTTPS или на localhost.",
    invalid: "Браузер вернул некорректные координаты. Попробуйте ещё раз.",
    failed: "Не удалось определить местоположение. Попробуйте ещё раз.",
  };

  function accuracyLabel(accuracy) {
    if (!Number.isFinite(accuracy) || accuracy <= 0) return "";
    if (accuracy >= 1000) {
      return `±${(accuracy / 1000).toLocaleString("ru-RU", { maximumFractionDigits: 1 })} км`;
    }
    return `±${Math.round(accuracy).toLocaleString("ru-RU")} м`;
  }

  function setup(map, options) {
    const button = document.getElementById("locate-button");
    const status = document.getElementById("location-status");
    if (!button || !status || !window.L) return null;

    const reduceMotion = Boolean(options && options.reduceMotion);
    const label = button.querySelector(".map-tool__label");
    let marker = null;
    let accuracyCircle = null;

    function setStatus(message, isError) {
      status.textContent = message;
      status.hidden = !message;
      status.classList.toggle("is-error", Boolean(isError));
    }

    function setBusy(isBusy) {
      button.disabled = isBusy;
      button.setAttribute("aria-busy", isBusy ? "true" : "false");
      button.classList.toggle("is-locating", isBusy);
      if (label) label.textContent = isBusy ? "Ищу…" : "Я здесь";
    }

    function fail(message) {
      setBusy(false);
      setStatus(message, true);
    }

    function showPosition(position) {
      const coords = position && position.coords;
      const lat = coords ? Number(coords.latitude) : NaN;
      const lng = coords ? Number(coords.longitude) : NaN;
      if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) {
        fail(MESSAGES.invalid);
        return;
      }

      const latlng = L.latLng(lat, lng);
      const accuracy = coords ? Number(coords.accuracy) : NaN;
      const radius = Number.isFinite(accuracy) && accuracy > 0 ? accuracy : 0;

      if (!accuracyCircle) {
        accuracyCircle = L.circle(latlng, {
          radius,
          color: "#2563eb",
          weight: 1.5,
          opacity: 0.6,
          fillColor: "#3b82f6",
          fillOpacity: 0.1,
          interactive: false,
        });
      } else {
        accuracyCircle.setLatLng(latlng);
        accuracyCircle.setRadius(radius);
      }
      if (radius > 0 && !map.hasLayer(accuracyCircle)) accuracyCircle.addTo(map);
      if (radius === 0 && map.hasLayer(accuracyCircle)) map.removeLayer(accuracyCircle);

      if (!marker) {
        marker = L.marker(latlng, {
          icon: L.divIcon({
            className: "user-location-icon",
            html: '<span class="user-location-marker" aria-hidden="true"><span class="user-location-marker__pulse"></span><span class="user-location-marker__dot"></span></span>',
            iconSize: [28, 28],
            iconAnchor: [14, 14],
          }),
          keyboard: false,
          zIndexOffset: 1200,
          riseOnHover: true,
        });
        marker.bindTooltip("Вы здесь", {
          direction: "top",
          offset: [0, -16],
          opacity: 0.96,
          className: "place-tooltip",
        });
        marker.addTo(map);
        const element = marker.getElement();
        if (element) element.setAttribute("aria-label", "Ваше местоположение");
      } else {
        marker.setLatLng(latlng);
      }

      button.classList.add("is-active");
      setBusy(false);
      const accuracyText = accuracyLabel(accuracy);
      setStatus(accuracyText ? `Вы здесь. Точность: ${accuracyText}.` : "Вы здесь.", false);
      map.setView(latlng, Math.max(map.getZoom(), 16), { animate: !reduceMotion });
    }

    function showError(error) {
      if (error && error.code === 1) fail(MESSAGES.denied);
      else if (error && error.code === 2) fail(MESSAGES.unavailable);
      else if (error && error.code === 3) fail(MESSAGES.timeout);
      else fail(MESSAGES.failed);
    }

    button.addEventListener("click", () => {
      if (!navigator.geolocation) {
        fail(MESSAGES.unsupported);
        return;
      }
      if (window.isSecureContext === false) {
        fail(MESSAGES.insecure);
        return;
      }
      if (button.disabled) return;

      setBusy(true);
      setStatus(MESSAGES.locating, false);
      try {
        navigator.geolocation.getCurrentPosition(showPosition, showError, {
          enableHighAccuracy: true,
          timeout: 15000,
          maximumAge: 0,
        });
      } catch (error) {
        fail(MESSAGES.failed);
      }
    });

    return {
      locate() {
        button.click();
      },
      getPosition() {
        return marker ? marker.getLatLng() : null;
      },
    };
  }

  window.TripmapLocate = { setup };
})();
