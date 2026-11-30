(function () {
  try {
    var saved = localStorage.getItem("karenbench-color-scheme");
    if (saved === "light" || saved === "dark") {
      var meta = document.querySelector('meta[name="color-scheme"]');
      if (meta) {
        meta.content = saved;
      }
    }
  } catch (_err) {
    /* Ignore storage access errors in restricted contexts */
  }
})();
