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
        if (!(coverImg instanceof HTMLImageElement) || galleryItems.length === 0) return;

        function selectByIndex(activeIndex) {
            galleryItems.forEach((figure, idx) => {
                const isSelected = idx === activeIndex;
                figure.classList.toggle("is-selected", isSelected);
                figure.setAttribute("aria-pressed", String(isSelected));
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
        const initialIndex = galleryItems.findIndex((figure) => figure.querySelector("img")?.src === coverImg.src);
        selectByIndex(initialIndex >= 0 ? initialIndex : 0);
    }

    function copyTextToClipboard(text) {
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            return navigator.clipboard.writeText(text).catch(() => fallbackCopy(text));
        }
        return fallbackCopy(text);
    }

    function fallbackCopy(text) {
        return new Promise((resolve, reject) => {
            try {
                const area = document.createElement("textarea");
                area.value = text;
                area.setAttribute("readonly", "");
                area.style.position = "fixed";
                area.style.opacity = "0";
                area.style.pointerEvents = "none";
                document.body.appendChild(area);
                area.select();
                const ok = document.execCommand("copy");
                area.remove();
                if (ok) resolve();
                else reject(new Error("copy failed"));
            } catch (err) {
                reject(err);
            }
        });
    }

    function createCopyButton(value, labelText) {
        const clean = (value || "").trim();
        if (!clean) return null;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "button-secondary ef-copy-btn";
        btn.textContent = "复制";
        btn.setAttribute("aria-label", "复制" + labelText + " " + clean);
        let timer = 0;
        btn.addEventListener("click", () => {
            copyTextToClipboard(clean).then(() => {
                if (timer) window.clearTimeout(timer);
                btn.classList.add("is-copied");
                btn.textContent = "已复制 ✓";
                timer = window.setTimeout(() => {
                    btn.classList.remove("is-copied");
                    btn.textContent = "复制";
                    timer = 0;
                }, 1800);
            }).catch(() => {});
        });
        return btn;
    }

    function initCopyButtons() {
        // Adjacent insertion preserves the exact textContent of business selector nodes.
        document.querySelectorAll("[data-order-number]").forEach((node) => {
            const btn = createCopyButton(node.textContent, "订单号");
            if (!btn) return;
            node.classList.add("ef-copy-anchor");
            node.insertAdjacentElement("afterend", btn);
        });
        document.querySelectorAll("[data-payment-no]").forEach((node) => {
            const btn = createCopyButton(node.textContent, "支付凭证");
            if (!btn) return;
            node.classList.add("ef-copy-anchor");
            node.insertAdjacentElement("afterend", btn);
        });
        document.querySelectorAll("td.orders-number > a, td.admin-order-number > a").forEach((link) => {
            const row = link.closest("tr[data-order-no]");
            const orderNo = row ? row.getAttribute("data-order-no") : link.textContent;
            const btn = createCopyButton(orderNo, "订单号");
            if (btn) link.insertAdjacentElement("afterend", btn);
        });
        document.querySelectorAll("[data-page-id='U03'] .catalog-sku").forEach((skuNode) => {
            const span = skuNode.querySelector("span");
            const btn = createCopyButton(span ? span.textContent : "", "商品 SKU");
            if (btn) skuNode.insertAdjacentElement("afterend", btn);
        });
    }

    function initQuantitySteppers() {
        const detailRoot = document.querySelector("[data-page-id='U03']");
        const detailStock = detailRoot ? Number.parseInt(detailRoot.getAttribute("data-stock") || "99", 10) : 99;
        const inputs = document.querySelectorAll("#purchase-quantity, form[data-cart-action='quantity'] input[name='quantity']");

        inputs.forEach((input) => {
            if (!(input instanceof HTMLInputElement) || input.closest(".ef-qty-stepper")) return;
            const isDetail = input.id === "purchase-quantity";
            const min = Math.max(1, Number.parseInt(input.min || "1", 10) || 1);
            const rawMax = Number.parseInt(input.max || "99", 10) || 99;
            const max = isDetail && Number.isFinite(detailStock) && detailStock > 0 ? Math.min(rawMax, detailStock) : rawMax;
            const initialValue = input.value;
            const form = input.closest("form");
            const updateBtn = !isDetail && form ? form.querySelector("button[type='submit']") : null;

            const wrapper = document.createElement("div");
            wrapper.className = "ef-qty-stepper";
            const dec = document.createElement("button");
            dec.type = "button";
            dec.className = "button-secondary ef-step-btn";
            dec.textContent = "−";
            dec.setAttribute("aria-label", "减少数量");

            const inc = document.createElement("button");
            inc.type = "button";
            inc.className = "button-secondary ef-step-btn";
            inc.textContent = "+";
            inc.setAttribute("aria-label", "增加数量");

            input.parentNode.insertBefore(wrapper, input);
            wrapper.append(dec, input, inc);

            const syncState = () => {
                const current = Number.parseInt(input.value, 10);
                dec.disabled = input.disabled || (Number.isFinite(current) && current <= min);
                inc.disabled = input.disabled || (Number.isFinite(current) && current >= max);
                if (updateBtn instanceof HTMLButtonElement) {
                    const dirty = input.value.trim() !== initialValue.trim();
                    updateBtn.classList.toggle("ef-qty-dirty", dirty);
                }
            };

            const stepBy = (delta) => {
                if (input.disabled) return;
                const parsed = Number.parseInt(input.value, 10);
                const base = Number.isFinite(parsed) ? parsed : min;
                const next = Math.min(max, Math.max(min, base + delta));
                input.value = String(next);
                input.dispatchEvent(new Event("input", { bubbles: true }));
                syncState();
            };

            dec.addEventListener("click", () => stepBy(-1));
            inc.addEventListener("click", () => stepBy(1));
            input.addEventListener("input", syncState);
            syncState();
        });
    }

    function initImageLightbox() {
        if (typeof HTMLDialogElement === "undefined") return;
        const coverContainer = document.querySelector("[data-page-id='U03'] [data-cover-image]");
        const giftboxContainer = document.querySelector("[data-page-id='U10'] .ef-giftbox-media");
        const targetContainer = coverContainer || giftboxContainer;
        if (!(targetContainer instanceof HTMLElement)) return;
        const mainImg = targetContainer.querySelector("img");
        if (!(mainImg instanceof HTMLImageElement)) return;

        let dialog = null;
        let stageImg = null;
        let counterEl = null;
        let captionEl = null;
        let prevBtn = null;
        let nextBtn = null;
        let slides = [];
        let currentIndex = 0;
        let lastTrigger = null;

        function collectSlides() {
            if (coverContainer) {
                const thumbs = [...document.querySelectorAll("[data-product-gallery] .ef-gallery-item img")];
                if (thumbs.length > 0) {
                    return thumbs.map((img, i) => ({
                        src: img.currentSrc || img.src,
                        alt: img.alt || mainImg.alt || ("商品图片 " + (i + 1)),
                        thumbNode: img.closest(".ef-gallery-item")
                    }));
                }
            }
            return [{ src: mainImg.currentSrc || mainImg.src, alt: mainImg.alt || "文创大图检视", thumbNode: null }];
        }

        function renderSlide(index) {
            if (!slides.length || !stageImg) return;
            currentIndex = (index + slides.length) % slides.length;
            const item = slides[currentIndex];
            stageImg.src = item.src;
            stageImg.alt = item.alt;
            if (counterEl) {
                const pad = (n) => String(n).padStart(2, "0");
                counterEl.textContent = pad(currentIndex + 1) + " / " + pad(slides.length);
            }
            if (captionEl) captionEl.textContent = item.alt;
            if (prevBtn) prevBtn.hidden = slides.length <= 1;
            if (nextBtn) nextBtn.hidden = slides.length <= 1;
            if (item.thumbNode instanceof HTMLElement) item.thumbNode.click();
        }

        function ensureDialog() {
            if (dialog) return dialog;
            dialog = document.createElement("dialog");
            dialog.className = "ef-lightbox";
            dialog.setAttribute("aria-label", "商品大图检视");
            dialog.innerHTML =
                '<div class="ef-lightbox-frame">' +
                    '<header class="ef-lightbox-bar">' +
                        '<div class="ef-lightbox-meta">' +
                            '<span class="ef-eyebrow" aria-hidden="true">SPECIMEN INSPECTOR</span>' +
                            '<strong class="ef-lightbox-counter ef-number">01 / 01</strong>' +
                            '<span class="ef-lightbox-caption"></span>' +
                        '</div>' +
                        '<button type="button" class="button-secondary ef-lightbox-btn ef-lightbox-close" aria-label="关闭大图检视">关闭 ESC</button>' +
                    '</header>' +
                    '<div class="ef-lightbox-stage">' +
                        '<button type="button" class="button-secondary ef-lightbox-btn ef-lightbox-nav ef-lightbox-prev" aria-label="上一张图片">‹</button>' +
                        '<img class="ef-lightbox-img" alt="">' +
                        '<button type="button" class="button-secondary ef-lightbox-btn ef-lightbox-nav ef-lightbox-next" aria-label="下一张图片">›</button>' +
                    '</div>' +
                '</div>';
            document.body.appendChild(dialog);
            stageImg = dialog.querySelector(".ef-lightbox-img");
            counterEl = dialog.querySelector(".ef-lightbox-counter");
            captionEl = dialog.querySelector(".ef-lightbox-caption");
            prevBtn = dialog.querySelector(".ef-lightbox-prev");
            nextBtn = dialog.querySelector(".ef-lightbox-next");
            const closeBtn = dialog.querySelector(".ef-lightbox-close");
            closeBtn.addEventListener("click", () => dialog.close());
            prevBtn.addEventListener("click", () => renderSlide(currentIndex - 1));
            nextBtn.addEventListener("click", () => renderSlide(currentIndex + 1));
            dialog.addEventListener("click", (event) => {
                if (event.target === dialog) dialog.close();
            });
            dialog.addEventListener("keydown", (event) => {
                if (slides.length > 1 && event.key === "ArrowLeft") { event.preventDefault(); renderSlide(currentIndex - 1); }
                else if (slides.length > 1 && event.key === "ArrowRight") { event.preventDefault(); renderSlide(currentIndex + 1); }
            });
            dialog.addEventListener("close", () => {
                if (lastTrigger instanceof HTMLElement) lastTrigger.focus();
            });
            return dialog;
        }

        function openLightbox(trigger) {
            lastTrigger = trigger;
            slides = collectSlides();
            const activeSrc = mainImg.currentSrc || mainImg.src;
            const matchIdx = slides.findIndex((s) => s.src === activeSrc);
            const modal = ensureDialog();
            if (typeof modal.showModal !== "function") return;
            renderSlide(matchIdx >= 0 ? matchIdx : 0);
            modal.showModal();
        }

        targetContainer.classList.add("ef-zoomable-media");
        const zoomBtn = document.createElement("button");
        zoomBtn.type = "button";
        zoomBtn.className = "button-secondary ef-zoom-trigger";
        zoomBtn.textContent = "放大检视 ⤢";
        zoomBtn.setAttribute("aria-label", "放大检视商品高清图");
        targetContainer.appendChild(zoomBtn);

        zoomBtn.addEventListener("click", () => openLightbox(zoomBtn));
        mainImg.addEventListener("click", () => openLightbox(zoomBtn));
    }

    function bootEnhancements() {
        initVisualHelpers();
        initCopyButtons();
        initQuantitySteppers();
        initImageLightbox();
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bootEnhancements, { once: true });
    else bootEnhancements();
})();
