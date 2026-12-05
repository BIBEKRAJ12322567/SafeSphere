/* Browser GPS geolocation helper for SafeSphere forms. */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    const btn = document.getElementById("btn-use-gps");
    if (!btn) return;
    const statusEl = document.getElementById("gps-status");
    const latInput = document.getElementById("id_latitude");
    const lngInput = document.getElementById("id_longitude");

    btn.addEventListener("click", function () {
      if (!navigator.geolocation) {
        if (statusEl) statusEl.textContent = "Geolocation is not supported by your browser.";
        return;
      }
      if (statusEl) statusEl.textContent = "Fetching GPS coordinates…";
      btn.disabled = true;

      navigator.geolocation.getCurrentPosition(
        function (pos) {
          const lat = pos.coords.latitude.toFixed(6);
          const lng = pos.coords.longitude.toFixed(6);
          if (latInput) latInput.value = lat;
          if (lngInput) lngInput.value = lng;
          if (statusEl) {
            statusEl.textContent = "Coordinates captured: " + lat + ", " + lng;
            statusEl.className = "small text-success ms-2";
          }
          btn.disabled = false;
        },
        function (err) {
          if (statusEl) {
            statusEl.textContent = "Unable to get location (" + err.message + ").";
            statusEl.className = "small text-danger ms-2";
          }
          btn.disabled = false;
        },
        { enableHighAccuracy: true, timeout: 8000 }
      );
    });
  });
})();
