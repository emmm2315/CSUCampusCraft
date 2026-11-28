(() => {
    "use strict";

    function showImageFallback(image) {
        if (!(image instanceof HTMLImageElement) || !image.hasAttribute("data-image-fallback")
                || image.dataset.imageFallbackUsed === "true") return;
        const fallback = image.getAttribute("data-image-fallback");
        if (!fallback || !fallback.startsWith("/") || fallback.startsWith("//")) return;
        image.dataset.imageFallbackUsed = "true";
        image.src = fallback;
    }

    document.addEventListener("error", (event) => showImageFallback(event.target), true);

    function resetForm(form) {
        delete form.dataset.submitting;
        form.classList.remove("is-submitting");
        form.removeAttribute("aria-busy");
        form.querySelectorAll("[data-submitting-control]").forEach((control) => {
            control.removeAttribute("aria-disabled");
            control.removeAttribute("data-submitting-control");
            if (control.hasAttribute("data-original-label")) {
                control.textContent = control.dataset.originalLabel;
                control.removeAttribute("data-original-label");
            }
        });
    }

    document.addEventListener("submit", (event) => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.hasAttribute("data-submit-state")
                || event.defaultPrevented) return;
        if (form.dataset.submitting === "true") {
            event.preventDefault();
            return;
        }
        form.dataset.submitting = "true";
        form.classList.add("is-submitting");
        form.setAttribute("aria-busy", "true");
        const submitter = event.submitter;
        if (submitter instanceof HTMLElement) {
            // Retain the enabled control so its name/value remains in the POST.
            submitter.setAttribute("aria-disabled", "true");
            submitter.setAttribute("data-submitting-control", "");
            if (submitter instanceof HTMLButtonElement) {
                submitter.dataset.originalLabel = submitter.textContent;
                submitter.textContent = submitter.dataset.submitLabel || "处理中…";
            }
        }
    });

    function checkImages() {
        document.querySelectorAll("img[data-image-fallback]").forEach((image) => {
            if (image.complete && image.naturalWidth === 0) showImageFallback(image);
        });
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", checkImages);
    else checkImages();

    window.addEventListener("pageshow", () => {
        document.querySelectorAll("form[data-submit-state]").forEach(resetForm);
        checkImages();
    });
})();


/* Pure presentation enhancement. The original form and fallback IIFE above is unchanged. */
(() => {
    "use strict";
    const key = "csucampuscraft.theme";
    const root = document.documentElement;
    const buttons = document.querySelectorAll(".ef-theme-toggle");

    function syncThemeButtons() {
        const dark = root.dataset.theme === "dark";
        buttons.forEach((button) => {
            button.setAttribute("aria-pressed", String(dark));
            button.setAttribute("aria-label", dark ? "切换为浅色外观" : "切换为深色外观");
            const label = button.querySelector(".ef-theme-label");
            if (label) label.textContent = dark ? "浅色外观" : "深色外观";
            button.hidden = false;
        });
    }

    buttons.forEach((button) => {
        button.addEventListener("click", () => {
            // The original theme update executes once; motion is an optional visual wrapper.
            let applied = false;
            const applyExistingTheme = () => {
                if (applied) return;
                applied = true;
                const next = root.dataset.theme === "dark" ? "light" : "dark";
                root.dataset.theme = next;
                try { localStorage.setItem(key, next); } catch (_) { /* Optional persistence. */ }
                syncThemeButtons();
            };
            try {
                const motion = window.CSUCampusCraftMotion;
                if (motion && typeof motion.runTheme === "function") motion.runTheme(button, applyExistingTheme);
                else applyExistingTheme();
            } catch (_) { applyExistingTheme(); }
        });
    });

    document.querySelectorAll(".site-nav > a[href]").forEach((link) => {
        const target = new URL(link.href, window.location.href);
        if (target.origin !== window.location.origin) return;
        const current = window.location.pathname;
        if (target.pathname === current || (target.pathname !== "/" && current.startsWith(target.pathname + "/"))) {
            link.setAttribute("aria-current", "page");
        }
    });

    window.addEventListener("storage", (event) => {
        if (event.key !== key) return;
        root.dataset.theme = event.newValue === "dark" ? "dark" : "light";
        syncThemeButtons();
    });
    window.addEventListener("pageshow", syncThemeButtons);
    syncThemeButtons();

    function focusErrorSummary() {
        const summary = document.querySelector(".error-summary[tabindex='-1']");
        if (summary instanceof HTMLElement) summary.focus();
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", focusErrorSummary, { once: true });
    else focusErrorSummary();
})();

/* Interactive progressive enhancements: gallery switcher, address quick-fill, and demo chips. */
(() => {
    "use strict";
    document.addEventListener("click", (event) => {
        const target = event.target instanceof Element ? event.target : null;
        if (!target) return;

        const userBtn = target.closest("[data-fill-username]");
        if (userBtn instanceof HTMLElement) {
            const input = document.getElementById("username");
            const pass = document.getElementById("password");
            if (input instanceof HTMLInputElement) {
                input.value = userBtn.dataset.fillUsername || "";
                if (pass instanceof HTMLInputElement) pass.focus();
            }
            return;
        }

        const labelBtn = target.closest("[data-fill-label]");
        if (labelBtn instanceof HTMLElement) {
            const input = document.getElementById("label");
            const nameInput = document.getElementById("receiverName");
            if (input instanceof HTMLInputElement) {
                input.value = labelBtn.dataset.fillLabel || "";
                if (nameInput instanceof HTMLInputElement) nameInput.focus();
            }
            return;
        }

        const addrBtn = target.closest("[data-fill-receiver-name]");
        if (addrBtn instanceof HTMLElement) {
            const nameInput = document.getElementById("receiverName");
            const phoneInput = document.getElementById("receiverPhone");
            const addressInput = document.getElementById("receiverAddress");
            if (nameInput instanceof HTMLInputElement) nameInput.value = addrBtn.dataset.fillReceiverName || "";
            if (phoneInput instanceof HTMLInputElement) phoneInput.value = addrBtn.dataset.fillReceiverPhone || "";
            if (addressInput instanceof HTMLTextAreaElement || addressInput instanceof HTMLInputElement) {
                addressInput.value = addrBtn.dataset.fillReceiverAddress || "";
            }
        }
    });

    function initVisualHelpers() {
        document.querySelectorAll(".ef-js-fill[hidden]").forEach((group) => {
            group.hidden = false;
        });

        const coverImg = document.querySelector("[data-cover-image] img");
        const galleryItems = [...document.querySelectorAll("[data-product-gallery] .ef-gallery-item")];
        const stripThumbs = [...document.querySelectorAll("[data-cover-strip] .ef-cover-thumb")];
        if (!(coverImg instanceof HTMLImageElement) || galleryItems.length === 0) return;

        // 同步更新下方相册与首屏缩略条的选中态
        function selectByIndex(activeIndex) {
            galleryItems.forEach((figure, idx) => {
                const isSelected = idx === activeIndex;
                figure.classList.toggle("is-selected", isSelected);
                figure.setAttribute("aria-pressed", String(isSelected));
            });
            stripThumbs.forEach((chip, idx) => {
                const isSelected = idx === activeIndex;
                chip.classList.toggle("is-selected", isSelected);
                chip.setAttribute("aria-pressed", String(isSelected));
            });
        }

        function bindThumbControl(node, thumb, index) {
            node.tabIndex = 0;
            node.setAttribute("role", "button");
            node.setAttribute("aria-label", thumb.alt ? "查看图片 " + (index + 1) + "：" + thumb.alt : "查看图片 " + (index + 1));
            const activate = () => {
                coverImg.src = thumb.currentSrc || thumb.src;
                coverImg.alt = thumb.alt || coverImg.alt;
                selectByIndex(index);
            };
            node.addEventListener("click", activate);
            node.addEventListener("keydown", (event) => {
                if (event.key === "Enter" || event.key === " ") {
                    event.preventDefault();
                    activate();
                }
            });
        }

        galleryItems.forEach((figure, index) => {
            const thumb = figure.querySelector("img");
            if (thumb instanceof HTMLImageElement) bindThumbControl(figure, thumb, index);
        });
        stripThumbs.forEach((chip, index) => {
            const thumb = chip.querySelector("img");
            if (thumb instanceof HTMLImageElement) bindThumbControl(chip, thumb, index);
        });
        const initialIndex = galleryItems.findIndex((figure) => figure.querySelector("img")?.src === coverImg.src);
        selectByIndex(initialIndex >= 0 ? initialIndex : 0);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initVisualHelpers, { once: true });
    else initVisualHelpers();
})();
