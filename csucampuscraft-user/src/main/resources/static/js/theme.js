/* Read the local visual preference before CSS paints; light is the default. */
(() => {
    "use strict";
    let theme = "light";
    try { if (localStorage.getItem("csucampuscraft.theme") === "dark") theme = "dark"; } catch (_) { /* Storage may be unavailable. */ }
    document.documentElement.dataset.theme = theme;
})();


/* Visual verification intensity only. It is not persisted or added to form data. */
(() => {
    "use strict";
    let mode = "full";
    try { if (new URLSearchParams(window.location.search).get("motion") === "calm") mode = "calm"; } catch (_) { /* Full is the safe visual default. */ }
    document.documentElement.dataset.efMotion = mode;
})();
