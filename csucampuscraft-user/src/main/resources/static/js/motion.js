/* CSUCampusCraft visual motion only. No requests, form serialization or business values. */
(() => {
    "use strict";
    const root = document.documentElement;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
    const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)");
    const introClasses = ["ef-enter-strip", "ef-enter-kicker", "ef-enter-title", "ef-enter-title-secondary", "ef-enter-panel", "ef-enter-row", "ef-enter-number"];
    const owned = new Set();
    const scrollPending = new Set();
    const detailStates = new Set();
    let initialized = false;
    let introExpired = false;
    let themeGeneration = 0;
    let themeRun = null;
    let parallaxFrame = 0;
    let scrollFrame = 0;
    let scrollObserver = null;
    let lastScrollY = 0;
    let hero = null;
    let siteHeader = null;
    let pointer = { x: 0, y: 0 };

    const enabled = () => !reduce.matches && root.classList.contains("ef-motion");
    const factor = () => root.dataset.efMotion === "calm" ? 0.5 : 1;
    function duration(token, fallback) {
        let milliseconds = fallback;
        try {
            const value = getComputedStyle(root).getPropertyValue(token).trim();
            const number = Number.parseFloat(value);
            if (Number.isFinite(number) && number >= 0) milliseconds = number * (value.endsWith("ms") ? 1 : value.endsWith("s") ? 1000 : 1);
        } catch (_) { /* CSS may be unavailable; keep a safe matching duration. */ }
        return milliseconds * factor();
    }

    function mech() {
        try { return getComputedStyle(root).getPropertyValue("--ef-mech").trim() || "cubic-bezier(.7,0,.2,1)"; }
        catch (_) { return "cubic-bezier(.7,0,.2,1)"; }
    }

    function clearIntro(element) {
        introClasses.forEach((name) => element.classList.remove(name));
        element.style.removeProperty("--ef-i");
        owned.delete(element);
    }

    function finishIntro() {
        introExpired = true;
        Array.from(owned).forEach(clearIntro);
    }

    function firstViewport(element) {
        if (!(element instanceof HTMLElement) || !element.getClientRects().length) return false;
        const rect = element.getBoundingClientRect();
        return rect.height > 0 && rect.width > 0 && rect.bottom > 0 && rect.top < innerHeight;
    }

    function canReveal(element) {
        const active = document.activeElement;
        if (active && active !== document.body && element.contains(active)) return false;
        if (element.matches(".error-summary") || element.querySelector(".error-summary")) return false;
        return firstViewport(element);
    }

    function enter(element, name, index) {
        if (!(element instanceof HTMLElement)) return;
        element.classList.add("is-in");
        if (!enabled() || introExpired || !canReveal(element)) return;
        if (typeof index === "number") element.style.setProperty("--ef-i", String(Math.min(index, 7)));
        element.classList.add(name);
        owned.add(element);
    }

    function entrance() {
        // A late loader must not hide a page the user is already reading.
        let domAvailableAt = 0;
        try {
            const navigation = performance.getEntriesByType("navigation")[0];
            domAvailableAt = navigation && navigation.domInteractive > 0 ? navigation.domInteractive : 0;
            if (!domAvailableAt && performance.timing) domAvailableAt = performance.timing.domInteractive - performance.timing.navigationStart;
        } catch (_) { /* Deferred loading remains safe without navigation timing. */ }
        if (document.hidden || (domAvailableAt > 0 && performance.now() - domAvailableAt > 1000)) { finishIntro(); return; }
        enter(document.querySelector(".ef-tri"), "ef-enter-strip");
        const main = document.getElementById("main-content");
        if (!main) return;
        enter(main.querySelector(".ef-eyebrow"), "ef-enter-kicker");
        const wordmark = main.querySelector(".ef-wordmark");
        if (wordmark && wordmark.querySelector(".ef-wordmark-main")) {
            enter(wordmark.querySelector(".ef-wordmark-main"), "ef-enter-title");
            enter(wordmark.querySelector(".ef-wordmark-secondary"), "ef-enter-title-secondary");
        } else enter(wordmark || main.querySelector("h1"), "ef-enter-title");
        main.querySelectorAll("[data-ef-reveal]").forEach((element) => enter(element, "ef-enter-panel"));
        const lists = new Set(main.querySelectorAll("[data-ef-stagger], .catalog-grid, table > tbody, .catalog-gallery, .admin-image-list"));
        lists.forEach((list) => {
            let index = 0;
            Array.from(list.children).forEach((element) => {
                if (!(element instanceof HTMLElement) || element.tagName === "TH:BLOCK") return;
                if (element.matches("tr") && !element.querySelector("td:not([colspan])")) return;
                if (firstViewport(element)) enter(element, "ef-enter-row", index++);
                else element.classList.add("is-in");
            });
        });
        main.querySelectorAll("[data-ef-number], .dashboard-count-value, .product-price, [data-order-amount]").forEach((element) => enter(element, "ef-enter-number"));
        // Longest authored timeline is 140 + 620 = 760ms; this is fail-open only.
        window.setTimeout(finishIntro, 940);
    }

    function cancelTheme() {
        if (!themeRun) return;
        const previous = themeRun;
        previous.apply();
        try { if (previous.transition) previous.transition.skipTransition(); } catch (_) { /* Visual API only. */ }
        try { if (previous.animation) previous.animation.cancel(); } catch (_) { /* Visual API only. */ }
        themeRun = null;
        root.classList.remove("ef-theme-transition");
    }

    function runTheme(button, applyExistingTheme) {
        let applied = false;
        const apply = () => { if (!applied) { applied = true; applyExistingTheme(); } };
        cancelTheme();
        const generation = ++themeGeneration;
        if (!enabled()) { apply(); return; }
        const current = { generation, apply, transition: null, animation: null };
        themeRun = current;
        const finish = () => {
            if (!themeRun || themeRun.generation !== generation) return;
            themeRun = null;
            root.classList.remove("ef-theme-transition");
        };
        const fade = () => {
            apply();
            if (!enabled() || typeof root.animate !== "function") { finish(); return; }
            try {
                current.animation = root.animate([{ opacity: 0.86 }, { opacity: 1 }], { duration: duration("--ef-dur-theme-fallback", 200), easing: mech() });
                current.animation.finished.then(finish, finish);
            } catch (_) { finish(); }
        };
        if (typeof document.startViewTransition !== "function") { fade(); return; }
        try {
            const rect = button.getBoundingClientRect();
            const x = Math.max(0, Math.min(innerWidth, rect.left + rect.width / 2));
            const y = Math.max(0, Math.min(innerHeight, rect.top + rect.height / 2));
            const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
            root.classList.add("ef-theme-transition");
            current.transition = document.startViewTransition(apply);
            current.transition.ready.then(() => {
                if (!themeRun || themeRun.generation !== generation || !enabled()) return;
                try {
                    current.animation = root.animate({ clipPath: ["circle(0px at " + x + "px " + y + "px)", "circle(" + radius + "px at " + x + "px " + y + "px)"] }, { duration: duration("--ef-dur-theme", 400), easing: mech(), pseudoElement: "::view-transition-new(root)" });
                    current.animation.finished.catch(() => {});
                } catch (_) { try { current.transition.skipTransition(); } catch (_) { /* Static fallback. */ } }
            }).catch(() => { apply(); finish(); });
            current.transition.finished.then(finish, () => { apply(); finish(); });
        } catch (_) { fade(); }
    }

    function wireDetails() {
        document.querySelectorAll(".order-cancel-confirmation, .admin-order-ship-confirmation, .customer-disable-confirmation").forEach((details) => {
            const summary = details.querySelector(":scope > summary");
            const content = Array.from(details.children).find((node) => node !== summary);
            if (!summary || !content) return;
            details.classList.add("ef-motion-confirmation");
            const state = { details, content, summary, animation: null, generation: 0, closing: false, supportsInert: "inert" in content, originalInert: content.inert };
            detailStates.add(state);
            const settle = (close) => {
                state.generation++;
                if (state.animation) { state.animation.cancel(); state.animation = null; }
                if (close) details.open = false;
                if (state.supportsInert) content.inert = state.originalInert;
                state.closing = false;
                details.classList.remove("ef-details-closing");
            };
            summary.addEventListener("click", (event) => {
                if (!enabled() || event.defaultPrevented || event.button > 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                const interactive = event.target instanceof Element ? event.target.closest("a,button,input,select,textarea") : null;
                if (interactive && interactive !== summary) return;
                if (typeof content.animate !== "function" || !state.supportsInert) return;
                event.preventDefault(); // Native summary only; no form/request listener.
                const reopen = state.closing;
                settle(false);
                const close = details.open && !reopen;
                const generation = ++state.generation;
                state.closing = close;
                if (!close) details.open = true;
                if (close && content.contains(document.activeElement)) summary.focus();
                content.inert = close ? true : state.originalInert;
                details.classList.toggle("ef-details-closing", close);
                const frames = close ? [{ opacity: 1, clipPath: "inset(0)" }, { opacity: 0, clipPath: "inset(0 0 100% 0)" }] : [{ opacity: 0.25, clipPath: "inset(0 0 100% 0)" }, { opacity: 1, clipPath: "inset(0)" }];
                try {
                    state.animation = content.animate(frames, { duration: duration(close ? "--ef-dur-details-close" : "--ef-dur-details-open", close ? 180 : 280), easing: mech() });
                    state.animation.finished.then(() => {
                        if (state.generation !== generation) return;
                        if (close) details.open = false;
                        state.animation = null;
                        state.closing = false;
                        content.inert = state.originalInert;
                        details.classList.remove("ef-details-closing");
                    }, () => {});
                } catch (_) { settle(close); }
            });
            details.addEventListener("toggle", () => { if (!details.open && state.animation) settle(false); });
        });
    }

    function wireRows() {
        document.querySelectorAll("table > tbody > tr").forEach((row) => {
            const cell = row.querySelector(":scope > td:not([colspan])");
            if (!cell) return;
            row.classList.add("ef-motion-row");
            cell.classList.add("ef-motion-trace-cell");
            const trace = document.createElement("span");
            trace.className = "ef-motion-row-trace";
            trace.setAttribute("aria-hidden", "true");
            cell.appendChild(trace);
        });
    }

    function wireButtonLabels() {
        // A pseudo-element paints both fill and its contrasting text at the same edge.
        // Original DOM text remains the only label consumed by submit-state logic.
        if (typeof MutationObserver !== "function" || typeof CSS === "undefined" || !CSS.supports("content", 'attr(data-ef-label) / ""')) return;
        // Summary and compact inline micro-controls keep immediate contrast feedback.
        const selector = "button:not(.ef-copy-btn):not(.ef-step-btn):not(.ef-zoom-trigger):not(.ef-lightbox-btn), a.button, .ef-btn:not(summary)";
        const sync = (button) => {
            if (!(button instanceof HTMLElement)) return;
            const text = button.textContent.replace(/\s+/g, " ").trim();
            if (button.getAttribute("data-ef-label") !== text) button.setAttribute("data-ef-label", text);
        };
        document.querySelectorAll(selector).forEach(sync);
        const observer = new MutationObserver((records) => {
            records.forEach((record) => {
                const element = record.target instanceof Element ? record.target : record.target.parentElement;
                if (!element) return;
                const button = element.closest(selector);
                if (button) sync(button);
            });
        });
        observer.observe(document.body, { subtree: true, childList: true, characterData: true });
        root.classList.add("ef-label-wipes");
    }

    function resetParallax() {
        if (parallaxFrame) { cancelAnimationFrame(parallaxFrame); parallaxFrame = 0; }
        pointer = { x: 0, y: 0 };
        root.style.removeProperty("--ef-parallax-x");
        root.style.removeProperty("--ef-parallax-y");
        root.style.removeProperty("--ef-contour-a-y");
        root.style.removeProperty("--ef-contour-b-y");
        root.style.removeProperty("--ef-hero-scroll-y");
    }

    function clearScrollSection(section) {
        if (!(section instanceof HTMLElement)) return;
        if (scrollObserver) scrollObserver.unobserve(section);
        section.classList.remove("ef-scroll-pending", "ef-scroll-in");
        scrollPending.delete(section);
    }

    function settleAllScrollReveals() {
        if (scrollObserver) { scrollObserver.disconnect(); scrollObserver = null; }
        Array.from(scrollPending).forEach(clearScrollSection);
    }

    function updateScrollState() {
        scrollFrame = 0;
        const y = Math.max(0, window.scrollY || 0);
        const delta = y - lastScrollY;
        lastScrollY = y;

        root.classList.toggle("ef-scrolled", y > 18);

        const maxScroll = Math.max(0, root.scrollHeight - window.innerHeight);
        const progress = maxScroll > 8 ? Math.min(1, Math.max(0, y / maxScroll)) : 0;
        root.style.setProperty("--ef-scroll-progress", progress.toFixed(4));

        const headerHasFocus = siteHeader instanceof HTMLElement && siteHeader.contains(document.activeElement);
        if (window.innerWidth <= 760 && !headerHasFocus) {
            if (y <= 132 || delta < -6) root.classList.remove("ef-header-tucked");
            else if (delta > 10 && y > 148) root.classList.add("ef-header-tucked");
        } else {
            root.classList.remove("ef-header-tucked");
        }

        if (!enabled()) {
            root.style.removeProperty("--ef-contour-a-y");
            root.style.removeProperty("--ef-contour-b-y");
            root.style.removeProperty("--ef-hero-scroll-y");
            return;
        }
        const scale = factor();
        const contourAY = Math.max(-76, -y * 0.075) * scale;
        const contourBY = Math.min(52, y * 0.05) * scale;
        const heroShiftY = Math.min(24, y * 0.08) * scale;
        root.style.setProperty("--ef-contour-a-y", contourAY.toFixed(2) + "px");
        root.style.setProperty("--ef-contour-b-y", contourBY.toFixed(2) + "px");
        root.style.setProperty("--ef-hero-scroll-y", heroShiftY.toFixed(2) + "px");
    }

    function wireScrollMotion() {
        siteHeader = document.querySelector(".site-header");
        lastScrollY = Math.max(0, window.scrollY || 0);
        const schedule = () => {
            if (!scrollFrame) scrollFrame = requestAnimationFrame(updateScrollState);
        };
        window.addEventListener("scroll", schedule, { passive: true });
        window.addEventListener("resize", schedule, { passive: true });
        updateScrollState();
    }

    function wireScrollReveal() {
        if (!enabled() || typeof IntersectionObserver !== "function") return;
        const main = document.getElementById("main-content");
        if (!main) return;
        const candidates = Array.from(main.querySelectorAll("[data-ef-scroll-reveal]")).filter((section) => {
            if (!(section instanceof HTMLElement) || !section.getClientRects().length) return false;
            if (section.matches(".error-summary") || section.querySelector(".error-summary")) return false;
            return section.getBoundingClientRect().top > window.innerHeight * 0.98;
        });
        if (!candidates.length) return;
        let userScrolled = (window.scrollY || 0) > 4;
        window.addEventListener("scroll", () => { if ((window.scrollY || 0) > 4) userScrolled = true; }, { passive: true });
        scrollObserver = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (!entry.isIntersecting) return;
                const section = entry.target;
                if (!(section instanceof HTMLElement)) return;
                if (scrollObserver) scrollObserver.unobserve(section);
                if (!enabled() || !userScrolled || (section.contains(document.activeElement) && document.activeElement !== document.body)) {
                    clearScrollSection(section);
                    return;
                }
                section.classList.add("ef-scroll-in");
                scrollPending.add(section);
                window.setTimeout(() => clearScrollSection(section), duration("--ef-dur-scroll-reveal", 380) + 60);
            });
        }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
        candidates.forEach((section) => scrollObserver.observe(section));
    }

    function wireParallax() {
        hero = document.querySelector(".ef-hero");
        if (!hero) return;
        hero.addEventListener("pointermove", (event) => {
            if (!enabled() || !finePointer.matches || event.pointerType === "touch") return;
            const rect = hero.getBoundingClientRect();
            const clamp = (n) => Math.max(-1, Math.min(1, n));
            pointer = { x: clamp((event.clientX - rect.left) / rect.width * 2 - 1) * 6 * factor(), y: clamp((event.clientY - rect.top) / rect.height * 2 - 1) * 6 * factor() };
            if (parallaxFrame) return;
            parallaxFrame = requestAnimationFrame(() => {
                parallaxFrame = 0;
                if (!enabled() || !finePointer.matches) { resetParallax(); return; }
                root.style.setProperty("--ef-parallax-x", pointer.x.toFixed(2) + "px");
                root.style.setProperty("--ef-parallax-y", pointer.y.toFixed(2) + "px");
            });
        }, { passive: true });
        hero.addEventListener("pointerleave", resetParallax, { passive: true });
        finePointer.addEventListener("change", resetParallax);
    }

    function stopMotion() {
        finishIntro();
        settleAllScrollReveals();
        cancelTheme();
        resetParallax();
        detailStates.forEach((state) => {
            state.generation++;
            if (state.animation) { state.animation.cancel(); state.animation = null; }
            if (state.closing) state.details.open = false;
            if (state.supportsInert) state.content.inert = state.originalInert;
            state.closing = false;
            state.details.classList.remove("ef-details-closing");
        });
        root.classList.remove("ef-motion");
    }

    window.CSUCampusCraftMotion = Object.freeze({ runTheme });

    function boot() {
        if (initialized) return;
        initialized = true;
        try {
            wireRows();
            wireButtonLabels();
            wireDetails();
            wireParallax();
            if (!reduce.matches) root.classList.add("ef-motion");
            wireScrollMotion();
            entrance();
            wireScrollReveal();
            document.addEventListener("focusin", (event) => {
                if (!(event.target instanceof Element)) return;
                if (siteHeader && siteHeader.contains(event.target)) root.classList.remove("ef-header-tucked");
                Array.from(owned).forEach((element) => { if (element.contains(event.target)) clearIntro(element); });
                Array.from(scrollPending).forEach((section) => { if (section.contains(event.target)) clearScrollSection(section); });
            });
            document.addEventListener("pointerover", (event) => {
                if (!(event.target instanceof Element)) return;
                const row = event.target.closest(".ef-motion-row, .product-card, .ef-record");
                if (row && owned.has(row)) clearIntro(row);
            }, { passive: true });
            reduce.addEventListener("change", () => {
                if (reduce.matches) stopMotion();
                else root.classList.add("ef-motion"); // Preference changes never replay entrance.
            });
            window.addEventListener("pagehide", stopMotion);
            window.addEventListener("pageshow", (event) => {
                if (event.persisted && !reduce.matches) root.classList.add("ef-motion");
            });
        } catch (_) { stopMotion(); }
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
    else boot();
})();
