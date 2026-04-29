const authRoot = document.querySelector("[data-auth-root]");

if (authRoot) {
    const tabs = authRoot.querySelectorAll("[data-tab-target]");
    const panes = authRoot.querySelectorAll("[data-tab-pane]");

    tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            const target = tab.dataset.tabTarget;

            tabs.forEach((btn) => btn.classList.remove("is-active"));
            panes.forEach((pane) => pane.classList.remove("is-active"));

            tab.classList.add("is-active");
            const pane = authRoot.querySelector(`[data-tab-pane="${target}"]`);
            if (pane) {
                pane.classList.add("is-active");
            }
        });
    });
}

const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function applyRevealAnimations() {
    const revealTargets = document.querySelectorAll(
        ".site-header, .flash, .hero-copy, .auth-panel, .auth-page-card, .verify-card, .dash-card, .insta-showcase, .insta-card, .insta-signup-card"
    );

    revealTargets.forEach((el, index) => {
        el.classList.add("reveal-item");
        el.style.setProperty("--reveal-delay", `${Math.min(index * 70, 500)}ms`);
    });

    if (prefersReducedMotion) {
        revealTargets.forEach((el) => el.classList.add("is-visible"));
        return;
    }

    const observer = new IntersectionObserver(
        (entries, obs) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-visible");
                    obs.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.12, rootMargin: "0px 0px -40px 0px" }
    );

    revealTargets.forEach((el) => observer.observe(el));
}

function createPointerGlow() {
    if (prefersReducedMotion || window.innerWidth < 768) {
        return;
    }

    const glow = document.createElement("div");
    glow.className = "pointer-glow";
    document.body.appendChild(glow);

    let rafId = null;
    let nextX = 0;
    let nextY = 0;

    const render = () => {
        glow.style.transform = `translate(${nextX - 140}px, ${nextY - 140}px)`;
        rafId = null;
    };

    document.addEventListener("mousemove", (event) => {
        nextX = event.clientX;
        nextY = event.clientY;
        if (!rafId) {
            rafId = window.requestAnimationFrame(render);
        }
    });
}

function initIndexCreativeStyling() {
    const homeShell = document.querySelector(".insta-home-shell");
    if (!homeShell) {
        return;
    }

    const phrases = [
        "Choose how you want to continue",
        "Unlock your wardrobe profile",
        "Secure style starts here",
    ];

    const copyTarget = homeShell.querySelector("[data-home-copy]");
    if (copyTarget && !prefersReducedMotion) {
        let phraseIndex = 0;
        window.setInterval(() => {
            phraseIndex = (phraseIndex + 1) % phrases.length;
            copyTarget.classList.add("is-changing");
            window.setTimeout(() => {
                copyTarget.textContent = phrases[phraseIndex];
                copyTarget.classList.remove("is-changing");
            }, 170);
        }, 2800);
    }

    if (!prefersReducedMotion) {
        const fxLayer = document.createElement("div");
        fxLayer.className = "home-fx-layer";
        for (let i = 0; i < 3; i += 1) {
            const blob = document.createElement("span");
            blob.className = "home-fx-blob";
            blob.style.setProperty("--blob-size", `${170 + i * 40}px`);
            blob.style.setProperty("--blob-left", `${i * 32}%`);
            blob.style.setProperty("--blob-delay", `${i * 0.8}s`);
            blob.style.setProperty("--blob-duration", `${9 + i * 2}s`);
            fxLayer.appendChild(blob);
        }
        homeShell.prepend(fxLayer);
    }

    const buttons = homeShell.querySelectorAll(".insta-home-actions .insta-choice-btn");
    buttons.forEach((button) => {
        button.addEventListener("mousemove", (event) => {
            const rect = button.getBoundingClientRect();
            const offsetX = (event.clientX - rect.left - rect.width / 2) / 10;
            const offsetY = (event.clientY - rect.top - rect.height / 2) / 10;
            button.style.transform = `translate(${offsetX}px, ${offsetY}px)`;
        });

        button.addEventListener("mouseleave", () => {
            button.style.transform = "translate(0px, 0px)";
        });

        button.addEventListener("click", (event) => {
            if (prefersReducedMotion) {
                return;
            }

            const rect = button.getBoundingClientRect();
            const ripple = document.createElement("span");
            ripple.className = "btn-ripple";

            const size = Math.max(rect.width, rect.height) * 2;
            ripple.style.width = `${size}px`;
            ripple.style.height = `${size}px`;
            ripple.style.left = `${event.clientX - rect.left - size / 2}px`;
            ripple.style.top = `${event.clientY - rect.top - size / 2}px`;

            button.appendChild(ripple);
            ripple.addEventListener("animationend", () => ripple.remove());
        });
    });

    const frame = homeShell.querySelector(".insta-phone-frame");
    if (frame && !prefersReducedMotion && window.innerWidth > 900) {
        homeShell.addEventListener("mousemove", (event) => {
            const rect = homeShell.getBoundingClientRect();
            const x = (event.clientX - rect.left) / rect.width;
            const y = (event.clientY - rect.top) / rect.height;
            const rotateY = (x - 0.5) * 10;
            const rotateX = (0.5 - y) * 8;
            frame.style.transform = `perspective(800px) rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;
        });

        homeShell.addEventListener("mouseleave", () => {
            frame.style.transform = "perspective(800px) rotateX(0deg) rotateY(0deg)";
        });
    }
}

function initSaleCatalogScroll() {
    const cards = document.querySelectorAll(".sale-card");
    if (!cards.length) {
        return;
    }

    if (prefersReducedMotion) {
        cards.forEach((card) => card.classList.add("is-inview"));
        return;
    }

    const observer = new IntersectionObserver(
        (entries, obs) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("is-inview");
                    obs.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.2, rootMargin: "0px 0px -30px 0px" }
    );

    cards.forEach((card) => observer.observe(card));
}

function initDashboardCart() {
    const addButtons = document.querySelectorAll("[data-add-cart]");
    const cartToggle = document.querySelector("[data-cart-toggle]");
    const cartPanel = document.querySelector("[data-cart-panel]");
    const cartOverlay = document.querySelector("[data-cart-overlay]");
    const cartClose = document.querySelector("[data-cart-close]");
    const cartItems = document.querySelector("[data-cart-items]");
    const cartEmpty = document.querySelector("[data-cart-empty]");
    const cartTotal = document.querySelector("[data-cart-total]");
    const cartCount = document.querySelector("[data-cart-count]");
    const checkoutButton = document.querySelector("[data-cart-checkout]");

    if (!addButtons.length || !cartToggle || !cartPanel || !cartItems) {
        return;
    }

    const storageKey = "atelier_vogue_cart";
    let cart = [];

    try {
        cart = JSON.parse(window.sessionStorage.getItem(storageKey) || "[]");
    } catch {
        cart = [];
    }

    const parsePrice = (rawPrice) => Number(String(rawPrice).replace(/[^0-9.]/g, "")) || 0;

    const saveCart = () => {
        window.sessionStorage.setItem(storageKey, JSON.stringify(cart));
    };

    const renderCart = () => {
        const grouped = new Map();

        cart.forEach((item) => {
            const existing = grouped.get(item.name);
            if (existing) {
                existing.qty += 1;
            } else {
                grouped.set(item.name, { ...item, qty: 1 });
            }
        });

        cartItems.innerHTML = "";
        let total = 0;

        grouped.forEach((item) => {
            total += item.priceValue * item.qty;
            const li = document.createElement("li");
            li.innerHTML = `
                <div class="cart-item-top">
                    <strong>${item.name}</strong>
                    <span>$${(item.priceValue * item.qty).toFixed(2)}</span>
                </div>
                <div class="cart-item-bottom">
                    <span class="cart-qty">Qty: ${item.qty}</span>
                    <button type="button" class="cart-remove-btn" data-remove-name="${item.name}">Remove</button>
                </div>
            `;
            cartItems.appendChild(li);
        });

        if (cartEmpty) {
            cartEmpty.style.display = cart.length ? "none" : "block";
        }
        if (cartTotal) {
            cartTotal.textContent = `$${total.toFixed(2)}`;
        }
        if (cartCount) {
            cartCount.textContent = String(cart.length);
        }
        if (checkoutButton) {
            checkoutButton.disabled = cart.length === 0;
        }
    };

    addButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const item = {
                name: button.dataset.name || "Item",
                priceRaw: button.dataset.price || "$0",
                priceValue: parsePrice(button.dataset.price || "$0"),
            };
            cart.push(item);
            saveCart();
            renderCart();
        });
    });

    cartItems.addEventListener("click", (event) => {
        const target = event.target;
        if (!(target instanceof HTMLElement)) {
            return;
        }

        const removeButton = target.closest("[data-remove-name]");
        if (!removeButton) {
            return;
        }

        const itemName = removeButton.getAttribute("data-remove-name");
        if (!itemName) {
            return;
        }

        const itemIndex = cart.findIndex((item) => item.name === itemName);
        if (itemIndex === -1) {
            return;
        }

        cart.splice(itemIndex, 1);
        saveCart();
        renderCart();
    });

    if (checkoutButton) {
        checkoutButton.addEventListener("click", () => {
            if (!cart.length) {
                return;
            }

            const grandTotal = cart.reduce((sum, item) => sum + item.priceValue, 0);
            window.alert(`Checkout complete. Total charged: $${grandTotal.toFixed(2)}`);
            cart = [];
            saveCart();
            renderCart();
            closeCart();
        });
    }

    const openCart = () => {
        cartPanel.classList.add("is-open");
        if (cartOverlay) {
            cartOverlay.classList.add("is-open");
        }
    };

    const closeCart = () => {
        cartPanel.classList.remove("is-open");
        if (cartOverlay) {
            cartOverlay.classList.remove("is-open");
        }
    };

    cartToggle.addEventListener("click", openCart);
    if (cartClose) {
        cartClose.addEventListener("click", closeCart);
    }
    if (cartOverlay) {
        cartOverlay.addEventListener("click", closeCart);
    }

    renderCart();
}

function initAutoLogoutOnExit() {
    const isAuthenticated = document.body.dataset.authenticated === "true";
    if (!isAuthenticated) {
        return;
    }

    let logoutSent = false;
    let internalNavigation = false;

    const markInternalNavigation = (targetUrl) => {
        try {
            const target = new URL(targetUrl, window.location.href);
            internalNavigation = target.origin === window.location.origin;
        } catch {
            internalNavigation = false;
        }
    };

    document.addEventListener("click", (event) => {
        const target = event.target;
        if (!(target instanceof Element)) {
            return;
        }
        const anchor = target.closest("a[href]");
        if (!anchor) {
            return;
        }
        markInternalNavigation(anchor.href);
    });

    document.addEventListener("submit", (event) => {
        const form = event.target;
        if (!(form instanceof HTMLFormElement)) {
            return;
        }
        const action = form.getAttribute("action") || window.location.href;
        markInternalNavigation(action);
    });

    const sendAutoLogout = () => {
        if (logoutSent || internalNavigation) {
            return;
        }

        logoutSent = true;
        const endpoint = "/auto-logout";

        if (navigator.sendBeacon) {
            navigator.sendBeacon(endpoint, new Blob([], { type: "application/octet-stream" }));
            return;
        }

        fetch(endpoint, {
            method: "POST",
            credentials: "same-origin",
            keepalive: true,
        }).catch(() => {});
    };

    window.addEventListener("beforeunload", sendAutoLogout);
    window.addEventListener("pagehide", (event) => {
        if (!event.persisted) {
            sendAutoLogout();
        }
    });
}

window.addEventListener("DOMContentLoaded", () => {
    document.body.classList.add("page-ready");
    applyRevealAnimations();
    createPointerGlow();
    initIndexCreativeStyling();
    initSaleCatalogScroll();
    initDashboardCart();
    initAutoLogoutOnExit();
});
