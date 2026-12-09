(function () {
    "use strict";

    const state = {
        medicines: [],
        filtered: [],
        view: "grid",
        category: "All",
        maxPrice: Infinity,
        rxOnly: false,
        page: 1,
        pageSize: 12,
        query: "",
        searchRows: [],
        forms: null,
        formView: "All",
        searchRequestId: 0
    };


    document.addEventListener("DOMContentLoaded", function () {
        setupNavigation();
        setupGlobalSearch();
        setupDemoPicker();
        setupFaq();
        setupHomeMedicines();
        setupSearchPage();
        setupMedicineDetail();
        setupScanner();
        setupDiseasePage();
        setupAssistant();
    });

    function setupNavigation() {
        const path = window.location.pathname;
        document.querySelectorAll("[data-nav]").forEach(function (link) {
            const target = link.getAttribute("data-nav");
            if (target === "/" ? path === "/" : path.startsWith(target || "")) {
                link.classList.add("active");
                link.setAttribute("aria-current", "page");
            }
        });

        const toggle = document.querySelector("[data-nav-toggle]");
        const nav = document.getElementById("mainNav");
        if (!toggle || !nav) return;

        toggle.addEventListener("click", function () {
            const open = nav.classList.toggle("open");
            toggle.setAttribute("aria-expanded", String(open));
        });
    }

    // Checked-medicines dropdown: choosing one opens its search right away.
    // The form also works without this (Show button, plain GET /search?q=).
    function setupDemoPicker() {
        document.querySelectorAll("[data-demo-picker]").forEach(function (form) {
            const select = form.querySelector("select[name='q']");
            if (!select) return;
            const current = new URLSearchParams(window.location.search).get("q");
            if (current && Array.prototype.some.call(select.options, function (o) { return o.value === current; })) {
                select.value = current;
            }
            select.addEventListener("change", function () {
                if (select.value) form.submit();
            });
        });
    }

    function setupGlobalSearch() {
        document.querySelectorAll("[data-global-search]").forEach(function (form) {
            const input = form.querySelector("input[name='q']");
            const box = form.querySelector(".search-suggest");
            let items = [];
            let activeIndex = -1;
            let requestId = 0;

            if (!input || !box) return;

            function hideSuggestions() {
                items = [];
                activeIndex = -1;
                requestId += 1;
                box.hidden = true;
                box.innerHTML = "";
                input.setAttribute("aria-expanded", "false");
                input.removeAttribute("aria-activedescendant");
            }

            function openSuggestion(item) {
                loadSuggestionsSoon.cancel();
                if (form.hasAttribute("data-suggest-inline")) {
                    input.value = item.name;
                    hideSuggestions();
                    form.dispatchEvent(new CustomEvent("medfinder:search", {
                        detail: { query: item.name },
                    }));
                    return;
                }
                window.location.href = "/search?q=" + encodeURIComponent(item.name);
            }

            function setActive(index) {
                const buttons = box.querySelectorAll("button[role='option']");
                activeIndex = index;
                buttons.forEach(function (button, position) {
                    button.setAttribute("aria-selected", String(position === index));
                });
                if (buttons[index]) {
                    input.setAttribute("aria-activedescendant", buttons[index].id);
                    buttons[index].scrollIntoView({ block: "nearest" });
                } else {
                    input.removeAttribute("aria-activedescendant");
                }
            }

            function renderSuggestions(list) {
                items = list;
                if (!list.length) {
                    hideSuggestions();
                    return;
                }
                box.innerHTML = list.map(function (item, index) {
                    const meta = [item.form, item.strength, item.pack].filter(Boolean).join(" · ");
                    const price = item.price
                        ? "Rs. " + formatPrice(item.price)
                            + (item.price_per_unit && item.unit
                                ? " (Rs. " + formatUnitPrice(item.price_per_unit) + "/" + escapeHtml(item.unit) + ")"
                                : "")
                        : "";
                    return '<button type="button" role="option" id="heroSuggestion' + index + '"'
                        + ' aria-selected="false" data-index="' + index + '">'
                        + '<span class="suggest-name">' + escapeHtml(item.name) + "</span>"
                        + '<span class="suggest-price">' + price + "</span>"
                        + '<span class="suggest-meta">' + escapeHtml(meta)
                        + (item.price_label ? " · " + escapeHtml(item.price_label) : "") + "</span>"
                        + "</button>";
                }).join("");
                box.hidden = false;
                input.setAttribute("aria-expanded", "true");
                activeIndex = -1;
            }

            function submitSearch() {
                if (activeIndex >= 0 && items[activeIndex]) {
                    openSuggestion(items[activeIndex]);
                    return;
                }
                loadSuggestionsSoon.cancel();
                const query = input.value.trim();
                if (form.hasAttribute("data-suggest-inline")) {
                    hideSuggestions();
                    if (query) {
                        form.dispatchEvent(new CustomEvent("medfinder:search", {
                            detail: { query: query },
                        }));
                    }
                    return;
                }
                window.location.href = query ? "/search?q=" + encodeURIComponent(query) : "/search";
            }

            form.addEventListener("submit", function (event) {
                event.preventDefault();
                submitSearch();
            });

            // Keep focus in the input so the click lands before any blur handler.
            box.addEventListener("mousedown", function (event) {
                event.preventDefault();
            });
            box.addEventListener("click", function (event) {
                const button = event.target.closest("button[data-index]");
                if (!button) return;
                const item = items[Number(button.dataset.index)];
                if (item) openSuggestion(item);
            });

            function loadSuggestions(query) {
                const current = ++requestId;
                fetchJson("/api/search-suggestions?q=" + encodeURIComponent(query)).then(function (data) {
                    if (current !== requestId || !input.matches(":focus")) return;
                    if (!data || !data.success) {
                        hideSuggestions();
                        return;
                    }
                    renderSuggestions(data.data || []);
                });
            }

            // Shows recommendations before anything is typed, then narrows them
            // to the typed prefix (a single letter is enough).
            input.addEventListener("focus", function () {
                if (!items.length) loadSuggestions(input.value.trim());
            });

            const loadSuggestionsSoon = debounce(function () {
                loadSuggestions(input.value.trim());
            }, 220);

            input.addEventListener("input", loadSuggestionsSoon);

            input.addEventListener("keydown", function (event) {
                if (event.key === "Escape") {
                    if (items.length) {
                        event.preventDefault();
                        hideSuggestions();
                    }
                    return;
                }
                if (event.key === "Enter") {
                    event.preventDefault();
                    submitSearch();
                    return;
                }
                if (!items.length) return;
                if (event.key === "ArrowDown") {
                    event.preventDefault();
                    setActive(activeIndex >= items.length - 1 ? 0 : activeIndex + 1);
                } else if (event.key === "ArrowUp") {
                    event.preventDefault();
                    setActive(activeIndex <= 0 ? items.length - 1 : activeIndex - 1);
                }
            });

            document.addEventListener("click", function (event) {
                if (!box.hidden && !form.contains(event.target)) hideSuggestions();
            });
        });
    }

    function setupFaq() {
        const faq = document.querySelector("[data-faq]");
        if (!faq) return;

        faq.addEventListener("click", function (event) {
            const button = event.target.closest("button");
            if (!button) return;

            const item = button.closest("article");
            const wasOpen = item.classList.contains("open");
            faq.querySelectorAll("article").forEach(function (article) {
                article.classList.remove("open");
                const icon = article.querySelector(".icon");
                if (icon) {
                    icon.classList.remove("icon-minus");
                    icon.classList.add("icon-plus");
                }
                const trigger = article.querySelector("button");
                if (trigger) trigger.setAttribute("aria-expanded", "false");
            });
            if (!wasOpen) {
                item.classList.add("open");
                const icon = item.querySelector(".icon");
                if (icon) {
                    icon.classList.remove("icon-plus");
                    icon.classList.add("icon-minus");
                }
                button.setAttribute("aria-expanded", "true");
            }
        });
    }

    async function setupHomeMedicines() {
        const container = document.querySelector("[data-home-medicines]");
        if (!container) return;

        container.innerHTML = skeletonCards(4);
        const data = await fetchJson("/api/cheapest");
        if (!data || !data.success) {
            container.innerHTML = emptyState("Medicine data is unavailable", "Please try again in a moment.");
            return;
        }
        container.innerHTML = data.data.slice(0, 4).map(renderMedicineCard).join("");
    }

    function setupSearchPage() {
        const form = document.getElementById("medicineSearchForm");
        if (!form) return;

        const input = document.getElementById("medicineSearchInput");
        const params = new URLSearchParams(window.location.search);
        const initialQuery = params.get("q") || "";
        if (input) input.value = initialQuery;

        form.addEventListener("submit", function (event) {
            event.preventDefault();
            runSearch(input.value.trim());
        });

        form.addEventListener("medfinder:search", function (event) {
            const query = event.detail && event.detail.query ? event.detail.query : "";
            runSearchSoon.cancel();
            runSearch(query.trim());
        });

        const runSearchSoon = debounce(function () {
            const query = input.value.trim();
            if (query.length >= 2) runSearch(query);
            else if (!query) showSearchPrompt();
        }, 280);
        input.addEventListener("input", runSearchSoon);

        document.querySelectorAll("[data-view]").forEach(function (button) {
            button.addEventListener("click", function () {
                state.view = button.getAttribute("data-view") || "grid";
                document.querySelectorAll("[data-view]").forEach((b) => {
                    b.classList.remove("active");
                    b.setAttribute("aria-pressed", "false");
                });
                button.classList.add("active");
                button.setAttribute("aria-pressed", "true");
                renderSearchResults();
            });
        });

        document.getElementById("categoryFilters").addEventListener("click", function (event) {
            const button = event.target.closest("button");
            if (!button) return;
            const category = button.dataset.category || "All";
            // Salt searches: load that form's listings instead of filtering
            // the 20 best matches (which are mostly one form).
            if (state.forms && (category === "All" ? state.formView && state.formView !== "All" : formCount(category))) {
                showFormListings(category);
                return;
            }
            state.category = category;
            this.querySelectorAll("button").forEach((b) => b.classList.remove("active"));
            button.classList.add("active");
            filterResults();
        });

        const formOverview = document.getElementById("formOverview");
        if (formOverview) {
            formOverview.addEventListener("click", function (event) {
                const button = event.target.closest("[data-form-family]");
                if (!button) return;
                showFormListings(button.getAttribute("data-form-family"));
            });
        }

        const maxPrice = document.getElementById("maxPrice");
        const maxPriceLabel = document.getElementById("maxPriceLabel");
        maxPrice.addEventListener("input", function () {
            const value = Number(maxPrice.value);
            const any = value >= Number(maxPrice.max);
            state.maxPrice = any ? Infinity : value;
            maxPriceLabel.textContent = any ? "Any price" : "Up to Rs. " + value;
            filterResults();
        });

        document.getElementById("rxOnly").addEventListener("change", function (event) {
            state.rxOnly = event.target.checked;
            filterResults();
        });

        document.getElementById("pagination").addEventListener("click", function (event) {
            const button = event.target.closest("button");
            if (!button || button.disabled) return;
            if (button.hasAttribute("data-page-next")) {
                state.page += 1;
            } else if (button.hasAttribute("data-page-prev")) {
                state.page -= 1;
            } else {
                state.page = Number(button.dataset.page || 1);
            }
            renderSearchResults();
            const panel = document.querySelector(".results-panel");
            if (panel) panel.scrollIntoView({ behavior: "smooth", block: "start" });
        });

        // Example searches in the empty / no-results states.
        document.getElementById("searchResults").addEventListener("click", function (event) {
            const button = event.target.closest("[data-example-query]");
            if (!button) return;
            const query = button.getAttribute("data-example-query");
            input.value = query;
            runSearch(query);
        });

        if (initialQuery) {
            runSearch(initialQuery);
        } else {
            showSearchPrompt();
        }
    }

    // Brands known to return results and a price comparison in the demo
    // catalog. Ciplox / Cifran are left out: their rows are mislabelled.
    const EXAMPLE_SEARCHES = ["Aceforce", "Dolo 650", "Telma 40", "Pan 40", "Azithral 500", "Metformin"];

    function exampleSearchButtons() {
        return '<div class="example-searches" role="group" aria-label="Example searches"><span>Try:</span>' +
            EXAMPLE_SEARCHES.map(function (q) {
                return '<button type="button" data-example-query="' + escapeHtml(q) + '">' + escapeHtml(q) + '</button>';
            }).join("") + '</div>';
    }

    function resetSearchResults() {
        state.medicines = [];
        state.filtered = [];
        state.page = 1;
        const pagination = document.getElementById("pagination");
        if (pagination) {
            pagination.hidden = true;
            pagination.innerHTML = "";
        }
    }

    // No query typed: no list, no count, no pages, just a prompt.
    function showSearchPrompt() {
        state.searchRequestId += 1; // drop any search still in flight
        resetSearchResults();
        clearCheaperAlternatives();
        renderSearchCorrection(null);
        renderSearchNotice(null);
        setText("resultCount", "Search for a medicine");
        document.getElementById("searchResults").innerHTML =
            '<div class="empty-state panel surface-only"><span class="feature-icon"><span class="icon icon-search"></span></span>' +
            '<h2>Search for a medicine</h2>' +
            '<p>Type a brand name, a composition (such as paracetamol) or what it is used for. ' +
            'Results show the price, pack size and form of each product.</p>' +
            exampleSearchButtons() + '</div>';
    }

    function noResultsState(query) {
        return '<div class="empty-state panel surface-only"><span class="feature-icon"><span class="icon icon-search"></span></span>' +
            '<h2>No medicines found' + (query ? ' for "' + escapeHtml(query) + '"' : '') + '</h2>' +
            '<p>Check the spelling, or search by brand name or ingredient.</p>' +
            exampleSearchButtons() + '</div>';
    }

    // A search the server did not answer is retried a few times (a free
    // cloud instance can take a minute to wake up), so a timeout or a 502 is
    // never shown as "No medicines found".
    const SEARCH_RETRY_DELAYS_MS = [3000, 8000, 15000];

    async function fetchSearchJson(url, requestId, countEl) {
        for (let attempt = 0; ; attempt++) {
            let response = null;
            try {
                response = await fetch(url, { cache: "no-store" });
            } catch (error) {
                response = null;
            }
            if (response && response.ok) {
                try {
                    return { data: await response.json(), failed: false };
                } catch (error) {
                    // fall through to a retry
                }
            } else if (response && response.status < 500) {
                return { data: null, failed: false };
            }
            if (attempt >= SEARCH_RETRY_DELAYS_MS.length || requestId !== state.searchRequestId) {
                return { data: null, failed: true };
            }
            if (countEl) countEl.textContent = "Server is waking up, trying again…";
            await new Promise(function (resolve) { setTimeout(resolve, SEARCH_RETRY_DELAYS_MS[attempt]); });
            if (requestId !== state.searchRequestId) return { data: null, failed: true };
        }
    }

    function serverBusyState(query) {
        return '<div class="empty-state panel surface-only" role="alert"><span class="feature-icon"><span class="icon icon-search"></span></span>' +
            '<h2>The server did not respond</h2>' +
            '<p>This is a server problem, not a missing medicine. Wait a few seconds and try again.</p>' +
            '<div class="example-searches"><button type="button" data-example-query="' + escapeHtml(query) + '">Try "' +
            escapeHtml(query) + '" again</button></div></div>';
    }

    async function runSearch(query, exact) {
        const container = document.getElementById("searchResults");
        const count = document.getElementById("resultCount");
        if (!query) {
            showSearchPrompt();
            return;
        }

        state.query = query;
        state.formView = "All";
        container.innerHTML = skeletonCards(6);
        count.textContent = "Searching…";
        const pagination = document.getElementById("pagination");
        if (pagination) pagination.hidden = true;
        const requestId = ++state.searchRequestId;
        const reply = await fetchSearchJson(
            "/api/search?q=" + encodeURIComponent(query) + (exact ? "&exact=1" : ""),
            requestId, count);
        // Ignore older responses when a user types a more specific query quickly.
        if (requestId !== state.searchRequestId) return;
        const data = reply.data;
        renderSearchCorrection(data && data.corrected_query, query);
        if (reply.failed) {
            // The server did not answer (asleep, restarting or overloaded).
            // That is not "no medicines found": say so and offer a retry.
            resetSearchResults();
            state.forms = null;
            renderFormOverview();
            renderSearchNotice(null);
            clearCheaperAlternatives();
            container.innerHTML = serverBusyState(query);
            count.textContent = "Server not responding";
            return;
        }
        if (!data || !data.success) {
            resetSearchResults();
            state.forms = null;
            renderFormOverview();
            renderSearchNotice(null);
            clearCheaperAlternatives();
            container.innerHTML = noResultsState(query);
            count.textContent = "0 results";
            return;
        }
        state.medicines = data.data || [];
        state.searchRows = state.medicines;
        state.forms = data.forms || null;
        state.page = 1;
        renderSearchNotice(data.notice, data.related);
        renderFormOverview();
        if (state.category !== "All" && formCount(state.category)) {
            showFormListings(state.category);
            return;
        }
        filterResults();
        loadCheaperAlternatives(data.data[0], requestId);
    }

    // --- form-overview:start
    // A salt search ("amoxicillin") lists tablets first, so capsules, syrups and
    // injections of the same salt did not show. The server reports how many
    // listings exist per form; each chip loads that form's listings.
    function formCount(family) {
        const forms = state.forms && state.forms.forms;
        if (!forms) return 0;
        const found = forms.find(function (f) { return f.family === family; });
        return found ? Number(found.count || 0) : 0;
    }

    function renderFormOverview(loadedCount) {
        const box = document.getElementById("formOverview");
        if (!box) return;
        const forms = state.forms && state.forms.forms;
        if (!forms || forms.length < 2) {
            box.hidden = true;
            box.innerHTML = "";
            return;
        }
        const active = state.formView || "All";
        const chips = ['<button type="button" data-form-family="All" class="' + (active === "All" ? "active" : "") +
            '" aria-pressed="' + (active === "All") + '">Best matches</button>'].concat(forms.map(function (f) {
            const on = active === f.family;
            return '<button type="button" data-form-family="' + escapeHtml(f.family) + '" class="' + (on ? "active" : "") +
                '" aria-pressed="' + on + '">' + escapeHtml(f.label) + ' <span class="form-count">' +
                escapeHtml(String(f.count)) + '</span></button>';
        }));
        let note = "";
        if (active !== "All") {
            const total = formCount(active);
            const label = (forms.find(function (f) { return f.family === active; }) || {}).label || active;
            note = '<p class="form-overview-note">Showing ' + escapeHtml(label.toLowerCase()) + ' listings' +
                (loadedCount && total > loadedCount ? ' (first ' + loadedCount + ' of ' + total + ', priced first)' : '') +
                '. Forms differ in dose and use: take the form your doctor prescribed.</p>';
        }
        box.innerHTML = '<p class="form-overview-title"><strong>Available forms</strong> of ' +
            escapeHtml(state.forms.ingredient || state.query) + ' in the catalog</p>' +
            '<div class="chip-group form-chips">' + chips.join("") + '</div>' + note;
        box.hidden = false;
    }

    function syncCategoryButtons(family) {
        const group = document.getElementById("categoryFilters");
        if (!group) return;
        group.querySelectorAll("button").forEach(function (b) {
            b.classList.toggle("active", (b.dataset.category || "All") === family);
        });
    }

    async function showFormListings(family) {
        const requestId = ++state.searchRequestId;
        state.category = family;
        state.formView = family;
        syncCategoryButtons(family);
        if (family === "All") {
            state.medicines = state.searchRows || [];
            renderFormOverview();
            filterResults();
            loadCheaperAlternatives(state.medicines[0], requestId);
            return;
        }
        const container = document.getElementById("searchResults");
        container.innerHTML = skeletonCards(6);
        const data = await fetchJson("/api/search?q=" + encodeURIComponent(state.query) +
            "&form=" + encodeURIComponent(family));
        if (requestId !== state.searchRequestId) return;
        // The list holds only this form, so the form filter keeps all of it.
        state.medicines = (data && data.success && data.data) || [];
        renderFormOverview(state.medicines.length);
        filterResults();
        loadCheaperAlternatives(state.medicines[0], requestId);
    }
    // --- form-overview:end

    // A misspelled search is retried with catalog spelling. Say plainly which
    // words were searched: a look-alike name can be a different medicine.
    function renderSearchCorrection(corrected, original) {
        const box = document.getElementById("searchCorrection");
        if (!box) return;
        if (!corrected) {
            box.hidden = true;
            box.innerHTML = "";
            return;
        }
        box.innerHTML = 'No exact match for <strong>' + escapeHtml(original) + '</strong>. Showing results for <strong>' +
            escapeHtml(corrected) + '</strong>; check the name matches your prescription. ' +
            '<button type="button" class="link-button" data-exact-search>Search only for "' + escapeHtml(original) + '"</button>';
        box.hidden = false;
        box.querySelector("[data-exact-search]").addEventListener("click", function () {
            runSearch(original, true);
        });
    }

    // Explains why a search has no price / no match, and lists same-ingredient
    // Indian products when one could be found. Never claims they are substitutes.
    function renderSearchNotice(notice, related) {
        const box = document.getElementById("searchNotice");
        if (!box) return;
        if (!notice) {
            box.hidden = true;
            box.innerHTML = "";
            return;
        }
        let html = '<strong>' + escapeHtml(notice.title || "Please note") + '</strong><p>' + escapeHtml(notice.message) + '</p>';
        if (related && related.length) {
            html += '<ul class="notice-related">' + related.map(function (r) {
                return '<li><a href="/medicine/' + encodeURIComponent(r.id) + '">' + escapeHtml(r.medicine_name) + '</a> · ' +
                    escapeHtml([r.strength, r.dosage_form].filter(Boolean).join(" · ")) +
                    ' · Rs. ' + escapeHtml(formatPrice(r.price)) + ' (catalog price)</li>';
            }).join("") + '</ul>';
        }
        box.innerHTML = html;
        box.hidden = false;
    }

    function clearCheaperAlternatives() {
        const panel = document.getElementById("cheaperAlternatives");
        if (!panel) return;
        panel.hidden = true;
        panel.innerHTML = "";
    }

    async function loadCheaperAlternatives(medicine, requestId) {
        const panel = document.getElementById("cheaperAlternatives");
        if (!panel) return;
        clearCheaperAlternatives();
        if (!medicine || !medicine.id) return;

        // The server may fetch current pharmacy prices first, which takes a few seconds.
        panel.innerHTML = '<p class="cheaper-loading" role="status">Checking current prices for cheaper same-composition options…</p>';
        panel.hidden = false;
        const data = await fetchJson("/api/substitutes/" + encodeURIComponent(medicine.id) + "?limit=6");
        if (requestId !== state.searchRequestId) return;
        clearCheaperAlternatives();
        renderDetailSummary(data);
        if (!data || !data.success) return;

        const cheaper = (data.same_composition_alternatives || []).filter(function (item) {
            return Number(item.savings_percent || 0) > 0 && Number(item.price || 0) > 0;
        });
        const options = (data.same_composition_options || []).filter(function (item) {
            return Number(item.price || 0) > 0;
        });
        const referenceOptions = (data.reference_price_options || []).filter(function (item) {
            return Number(item.price || 0) > 0;
        });
        if (!cheaper.length && !options.length && !referenceOptions.length) return;

        const priceKnown = cheaper.length > 0;
        const estimated = !priceKnown && options.some(function (item) {
            return Number(item.estimated_savings_percent || 0) > 0;
        });
        const referencePriceMissing = !data.reference_price_available;
        const referencePriceCurrent = Boolean(data.reference_price_is_current);
        const eyebrow = priceKnown
            ? 'Save on the same content'
            : estimated
                ? 'Estimated saving (catalog prices)'
                : referencePriceMissing
                    ? 'No recorded price for this medicine'
                    : referencePriceCurrent ? 'No cheaper current listing found' : 'Current price not confirmed';
        const blurb = priceKnown
            ? 'Same ingredients and strength, both prices checked recently. Not proven interchangeable: ask your doctor or pharmacist.'
            : estimated
                ? 'Same ingredients, strength and form. Savings are estimates from old catalog prices; check at your pharmacy. Ask your doctor or pharmacist before switching.'
            : referencePriceMissing
                ? 'No price for this medicine. These have the same ingredients, strength and form, at old catalog prices. Ask your doctor or pharmacist.'
                : referencePriceCurrent
                    ? 'No cheaper current price found. The options below have old catalog prices, so no saving is claimed.'
                    : 'Same ingredients, strength and form. Prices are old catalog prices, so no saving is claimed. Ask your doctor or pharmacist before switching.';
        const items = priceKnown ? cheaper : options;
        const catalogHtml = !items.length ? '' : '<div class="cheaper-head">' +
            '<div><p class="eyebrow">' + eyebrow + '</p>' +
            '<h2>' + (priceKnown ? 'Cheaper options for ' : 'Same-composition catalog options for ') +
            escapeHtml(medicine.medicine_name || medicine.name || 'this medicine') + '</h2>' +
            '<p>' + blurb + '</p>' +
            (data.injectable_note ? '<p class="injectable-note">' + escapeHtml(data.injectable_note) + '</p>' : '') +
            '</div>' +
            '<span class="count-badge">' + items.length + '</span>' +
            '</div>' +
            (items.length > 1 ? sortToggle() : '') +
            '<div class="cheaper-list" data-cheaper-list>' + renderCheaperItems(items, priceKnown, "unit") + '</div>';

        // A published generic list price prices a different product. A per-unit
        // difference is shown only when the list and this brand's price are both current.
        const referenceHtml = !referenceOptions.length ? '' : '<div class="cheaper-reference">' +
            '<p class="eyebrow">Jan Aushadhi list price</p>' +
            '<p class="cheaper-reference-note">' + escapeHtml(referenceNote(referenceOptions[0])) + '</p>' +
            '<div class="cheaper-list">' + referenceOptions.slice(0, 3).map(function (item) {
                const unit = item.unit || 'unit';
                const unitLabel = item.price_per_unit
                    ? 'Rs. ' + formatUnitPrice(item.price_per_unit) + ' per ' + unit
                    : '';
                const observed = formatDateValue(item.observed_at);
                const dateLabel = observed
                    ? 'List dated ' + observed + (item.price_is_current ? '' : ' (over a year old)')
                    : (item.edition ? 'Edition ' + item.edition + ', list date not published' : 'List date not published');
                const pill = item.price_is_current && Number(item.savings_percent || 0) > 0
                    ? '<small class="savings-badge ' + savingsClass(item.savings_percent) + '">Save ' + Number(item.savings_percent).toFixed(0) + '%</small>'
                    : Number(item.estimated_savings_percent || 0) > 0
                        ? '<small class="savings-badge estimated">Est. save ' + Number(item.estimated_savings_percent).toFixed(0) + '%</small>'
                        : '';
                return '<div class="cheaper-item cheaper-item-static">' +
                    '<div class="cheaper-copy"><strong>' + escapeHtml(item.product_name || 'Generic product') + '</strong>' +
                    '<small>' + escapeHtml(item.composition || 'Same recorded composition') + ' · ' + escapeHtml(item.pack || 'Pack unknown') + '</small>' +
                    '<small>' + escapeHtml(dateLabel) + '</small></div>' +
                    cheaperPriceBlock(item.price, pill, 'Jan Aushadhi list price', unitLabel) +
                    '</div>';
            }).join('') + '</div></div>';

        panel.innerHTML = catalogHtml + referenceHtml;
        panel.hidden = false;
        const toggle = panel.querySelector("[data-sort-toggle]");
        if (toggle) {
            toggle.addEventListener("click", function (event) {
                const button = event.target.closest("[data-sort]");
                if (!button) return;
                toggle.querySelectorAll("[data-sort]").forEach(function (b) {
                    b.setAttribute("aria-pressed", b === button ? "true" : "false");
                });
                panel.querySelector("[data-cheaper-list]").innerHTML = renderCheaperItems(items, priceKnown, button.dataset.sort);
            });
        }
    }

    function sortToggle() {
        return '<div class="sort-toggle" role="group" aria-label="Sort options" data-sort-toggle>' +
            '<span>Sort by</span>' +
            '<button type="button" data-sort="unit" aria-pressed="true">Price per unit</button>' +
            '<button type="button" data-sort="pack" aria-pressed="false">Pack price</button></div>';
    }

    // One price column for every card, always in the same order:
    // price, saving pill, where the price comes from, price per unit.
    function cheaperPriceBlock(price, pill, source, unitLabel) {
        return '<div class="cheaper-price"><span class="cheaper-amount">Rs. ' + formatPrice(price) + '</span>' +
            (pill || '') +
            '<small class="cheaper-source">' + escapeHtml(source) + '</small>' +
            (unitLabel ? '<small class="cheaper-unit">' + escapeHtml(unitLabel) + '</small>' : '') +
            '</div>';
    }

    // Visible dosage form + strength on each option card ("Injection · 200mg"),
    // so it is clear the list compares the same form as the medicine.
    function formChip(item) {
        const text = [item.dosage_form, item.strength].filter(Boolean).join(' · ');
        const listed = listingLabel(item);
        return (text ? '<span class="form-chip">' + escapeHtml(text) + '</span>' : '') +
            (listed ? '<small class="listing-label">' + escapeHtml(listed) + '</small>' : '');
    }

    function outlierNote(item) {
        return item.price_outlier_low
            ? '<small class="price-outlier-note">' + escapeHtml(item.price_note || 'Unusually low catalog price: may be old or wrong. Check at the pharmacy.') + '</small>'
            : '';
    }

    function renderCheaperItems(items, priceKnown, mode) {
        const badges = alternativeBadges(items, priceKnown);
        return sortAlternatives(items, mode).map(function (item) {
            const unitLabel = item.price_per_unit_value
                ? 'Rs. ' + formatUnitPrice(item.price_per_unit_value) + ' per unit'
                : (item.savings_basis === 'per pack' ? 'Same pack size'
                    : (item.price_basis ? 'Price per listed pack' : ''));
            const labels = badges[String(item.id)] || [];
            const verified = priceKnown && item.savings_reliable;
            const pill = verified
                ? '<small class="savings-badge ' + savingsClass(item.savings_percent) + '">Save ' + Number(item.savings_percent).toFixed(0) + '%</small>'
                : Number(item.estimated_savings_percent || 0) > 0
                    ? '<small class="savings-badge estimated">Est. save ' + Number(item.estimated_savings_percent).toFixed(0) + '%</small>'
                    : item.listed_price_lower
                        ? '<small class="savings-badge estimated">Lower listed price</small>'
                        : '';
            const checked = verified ? formatDateValue(item.price_checked_at) : '';
            const source = verified ? (checked ? 'Checked ' + checked : 'Recently checked price') : 'Catalog price (unverified)';
            return '<a class="cheaper-item" href="/medicine/' + encodeURIComponent(item.id) + '">' +
                '<div class="cheaper-copy"><strong>' + escapeHtml(item.medicine_name) + '</strong>' +
                formChip(item) +
                '<small>' + escapeHtml(item.brand_name || item.manufacturer || 'Same composition') +
                ' · ' + escapeHtml(item.pack_size || (item.price_basis ? 'Pack size not recorded' : 'Pack unknown')) + '</small>' +
                outlierNote(item) +
                '</div>' +
                cheaperPriceBlock(item.price, pill, source, unitLabel) +
                (item.composition ? '<span class="cheaper-salt">' + escapeHtml(item.composition) + '</span>' : '') +
                (labels.length ? '<span class="pick-badges">' + labels.map(function (label) {
                    return '<span class="pick-badge' + (label === 'Verified saving' ? ' verified' : '') + '">' + escapeHtml(label) + '</span>';
                }).join('') + '</span>' : '') +
                '</a>';
        }).join('');
    }

    // The detail page's summary box, filled from the same /api/substitutes answer
    // as the list below it. No other request is made.
    function renderDetailSummary(data) {
        const box = document.getElementById("detailSummary");
        if (!box) return;
        const summary = alternativesSummary(data);
        box.dataset.tone = summary.tone;
        box.querySelector("[data-summary-text]").textContent = summary.text;
    }

    // --- alternatives-summary:start
    // Pure functions (no DOM, no network). test_detail_page.py runs this block in node.
    function summaryRupees(value) {
        const number = Math.round(Number(value || 0) * 100) / 100;
        return "Rs. " + (Number.isInteger(number) ? String(number) : number.toFixed(2));
    }

    function summaryPrice(item) {
        return summaryRupees(item.price) + (item.pack_size ? " for " + item.pack_size : "") +
            (Number(item.price_per_unit_value || 0) > 0 ? " (" + summaryRupees(item.price_per_unit_value) + " per unit)" : "");
    }

    function unitPriceOf(item) {
        return Number(item.price_per_unit_value || 0) || Number(item.price || 0);
    }

    // An implausibly low catalog price (flagged by the server) is listed after the others.
    function outlierRank(item) {
        return item && item.price_outlier_low ? 1 : 0;
    }

    function sortAlternatives(items, mode) {
        return (items || []).slice().sort(function (a, b) {
            const flagged = outlierRank(a) - outlierRank(b);
            if (flagged) return flagged;
            if (mode === "pack") return Number(a.price || 0) - Number(b.price || 0) || unitPriceOf(a) - unitPriceOf(b);
            return unitPriceOf(a) - unitPriceOf(b) || Number(a.price || 0) - Number(b.price || 0);
        });
    }

    // Labels that are true of the listed options only: the lowest pack price, the
    // lowest price per unit, and a saving backed by two prices checked within 30 days.
    function alternativeBadges(items, priceKnown) {
        const list = (items || []).filter(function (item) { return !item.price_outlier_low; });
        const badges = {};
        function add(item, label) {
            const key = String(item.id);
            (badges[key] = badges[key] || []).push(label);
        }
        if (list.length > 1) {
            add(sortAlternatives(list, "pack")[0], "Cheapest pack");
            if (list.some(function (item) { return Number(item.price_per_unit_value || 0) > 0; })) {
                add(sortAlternatives(list, "unit")[0], "Lowest per unit");
            }
        }
        if (priceKnown) {
            list.forEach(function (item) {
                if (item.savings_reliable && Number(item.savings_percent || 0) > 0) add(item, "Verified saving");
            });
        }
        return badges;
    }

    // "Listed as: Injection (pack price)": an injection or infusion is priced per
    // listed pack (vial, ampoule or bottle), not per dose.
    function isInjectableForm(form) {
        return /\b(injection|infusion)s?\b/i.test(String(form || ""));
    }

    function listingLabel(item) {
        const form = String((item && (item.dosage_form || item.form)) || "").trim();
        if (!isInjectableForm(form)) return "";
        const name = /infusion/i.test(form) ? "Infusion" : "Injection";
        return "Listed as: " + name + " (pack price, not per dose)";
    }

    function alternativesSummary(data) {
        const caution = " Same ingredients, strength and form does not make them interchangeable: ask your doctor or pharmacist before switching.";
        if (!data || !data.success) {
            return { tone: "muted", text: "Same-composition options could not be loaded right now. Ask your pharmacist about lower-priced options." };
        }
        if (data.comparison_status === "restricted_class") {
            return {
                tone: "warning",
                text: "No alternatives are shown for this medicine" +
                    (data.restricted_class_reason ? " because " + data.restricted_class_reason : "") +
                    ". Any change to this kind of medicine needs your doctor's or pharmacist's advice."
            };
        }
        const cheaper = (data.same_composition_alternatives || []).filter(function (item) {
            return Number(item.savings_percent || 0) > 0 && Number(item.price || 0) > 0;
        });
        const options = (data.same_composition_options || []).filter(function (item) {
            return Number(item.price || 0) > 0;
        });
        const references = (data.reference_price_options || []).filter(function (item) {
            return Number(item.price || 0) > 0;
        });
        function count(total, shown, words) {
            const n = Math.max(Number(total || 0), shown);
            return n + " " + words.replace("option", n === 1 ? "option" : "options") +
                (n > shown ? " (the " + shown + " lowest per unit are listed)" : "");
        }
        if (cheaper.length) {
            const best = sortAlternatives(cheaper, "unit")[0];
            return {
                tone: "verified",
                text: count(data.same_composition_count, cheaper.length, "cheaper same-composition option") +
                    " with recently checked prices. Lowest per unit is " + best.medicine_name + " at " + summaryPrice(best) +
                    ", a verified saving of " + Number(best.savings_percent).toFixed(0) + "% " + (best.savings_basis || "per unit") +
                    " (both prices checked in the last 30 days)." + caution
            };
        }
        if (options.length) {
            const plausible = options.filter(function (item) { return !item.price_outlier_low; });
            const best = sortAlternatives(plausible.length ? plausible : options, "unit")[0];
            const estimate = Number(best.estimated_savings_percent || 0);
            let text = count(data.same_composition_option_count, options.length, "same-composition option") +
                " at catalog prices. " + (Number(best.price_per_unit_value || 0) > 0 ? "Lowest per unit" : "Lowest listed price") +
                " is " + best.medicine_name + " at " + summaryPrice(best);
            if (estimate > 0) {
                text += ", an estimated " + estimate.toFixed(0) + "% less per unit than this medicine's catalog price" +
                    " (estimated saving vs catalog price; prices not verified as current).";
            } else if (data.injectable) {
                text += ". Pack sizes are not recorded for most injections, so no saving percentage is estimated." +
                    " Injections are given by a doctor or nurse, and the product used is the prescriber's decision.";
            } else if (!data.reference_price_available) {
                text += ". This medicine has no recorded price, so no saving is estimated.";
            } else {
                text += ". No saving against this medicine's catalog price is estimated.";
            }
            return { tone: estimate > 0 ? "estimated" : "muted", text: text + caution };
        }
        if (references.length) {
            return {
                tone: "muted",
                text: "No other brand with the same composition and a recorded price was found. A Jan Aushadhi list price for the same ingredients and strength is shown with the price." + caution
            };
        }
        return {
            tone: "muted",
            text: "No other product with the same recorded ingredients, strength and form and a recorded price was found for this medicine."
        };
    }
    // --- alternatives-summary:end

    function savingsClass(percent) {
        const value = Number(percent || 0);
        return value > 50 ? "high" : value > 25 ? "medium" : "low";
    }

    function filterResults() {
        state.filtered = state.medicines.filter(function (item) {
            const price = Number(item.price || 0);
            const rx = String(item.prescription_required || "").toLowerCase();
            const categoryOk = state.category === "All" || formFamily(item.dosage_form || item.form) === state.category;
            const priceOk = !price || price <= state.maxPrice;
            const rxOk = !state.rxOnly || rx === "true" || rx === "1" || rx.includes("required");
            return categoryOk && priceOk && rxOk;
        });
        state.page = 1;
        renderSearchResults();
    }

    function renderSearchResults() {
        const container = document.getElementById("searchResults");
        const count = document.getElementById("resultCount");
        const pagination = document.getElementById("pagination");
        if (!container) return;

        container.classList.toggle("list-mode", state.view === "list");
        container.dataset.viewMode = state.view;

        const total = state.filtered.length;
        if (!total) {
            count.textContent = "0 results";
            container.innerHTML = state.medicines.length
                ? emptyState("No medicines match these filters", "Try another form, or move the price slider to Any price.")
                : noResultsState(state.query);
            pagination.hidden = true;
            pagination.innerHTML = "";
            return;
        }

        // Only pages that hold results exist; keep the current page inside them.
        const totalPages = Math.max(1, Math.ceil(total / state.pageSize));
        state.page = Math.min(Math.max(1, Math.floor(Number(state.page) || 1)), totalPages);

        const start = (state.page - 1) * state.pageSize;
        const pageItems = state.filtered.slice(start, start + state.pageSize);
        container.innerHTML = pageItems.map(function (item, index) {
            return state.view === "list" ? renderMedicineRow(item, index) : renderMedicineCard(item, index);
        }).join("");

        const noun = total === 1 ? " result" : " results";
        count.textContent = totalPages > 1
            ? "Showing " + (start + 1) + "–" + (start + pageItems.length) + " of " + total + noun
            : total + noun;

        if (totalPages <= 1) {
            pagination.hidden = true;
            pagination.innerHTML = "";
            return;
        }
        let html = '<button type="button" data-page-prev' + (state.page === 1 ? " disabled" : "") + '>Previous</button>';
        for (let page = 1; page <= totalPages; page += 1) {
            const current = page === state.page;
            html += '<button type="button" data-page="' + page + '" aria-label="Page ' + page + '"' +
                (current ? ' class="active" aria-current="page"' : "") + ">" + page + "</button>";
        }
        html += '<button type="button" data-page-next' + (state.page === totalPages ? " disabled" : "") + '>Next</button>';
        pagination.innerHTML = html;
        pagination.hidden = false;
    }

    function setupMedicineDetail() {
        const page = document.querySelector("[data-medicine-id]");
        if (!page) return;

        const id = page.dataset.medicineId;
        const container = document.getElementById("medicineDetail");
        fetchJson("/api/medicine/" + encodeURIComponent(id)).then(function (data) {
            if (!data || !data.success) {
                container.innerHTML = emptyState("Medicine not found", "The existing details API returned no matching medicine.");
                return;
            }
            container.innerHTML = renderMedicineDetail(data.data);
            // Same list, same wording and same code as the search page.
            loadCheaperAlternatives(data.data, state.searchRequestId);
        });
    }

    function setupScanner() {
        const uploadZone = document.getElementById("uploadZone");
        const input = document.getElementById("prescriptionFile");
        if (!uploadZone || !input) return;

        const dropCard = uploadZone.querySelector(".drop-card");
        const preview = document.getElementById("scanPreview");
        const previewFrame = document.getElementById("previewFrame");
        const detectedPanel = document.getElementById("detectedPanel");
        const detectedList = document.getElementById("detectedList");
        const unmatchedPanel = document.getElementById("unmatchedPanel");
        const unmatchedList = document.getElementById("unmatchedList");
        const ocrTextPanel = document.getElementById("ocrTextPanel");
        const ocrText = document.getElementById("ocrText");
        const ocrProvider = document.getElementById("ocrProvider");
        const ocrProviderLabels = {
            "gemini": "Google Gemini",
            "google-vision": "Google Vision",
            "tesseract": "Tesseract",
            "pdf-text-layer": "PDF text layer"
        };
        const statusRegion = document.getElementById("scanStatus");
        const reset = document.querySelector("[data-scan-reset]");
        let scanRequest = 0;

        function announce(message) {
            if (statusRegion) statusRegion.textContent = message;
        }

        ["dragover", "dragleave", "drop"].forEach(function (name) {
            uploadZone.addEventListener(name, function (event) {
                event.preventDefault();
                dropCard.classList.toggle("dragging", name === "dragover");
                if (name === "drop" && event.dataTransfer.files[0]) {
                    startScan(event.dataTransfer.files[0]);
                }
            });
        });

        const fileTrigger = uploadZone.querySelector("[data-file-trigger]");
        if (fileTrigger) {
            fileTrigger.addEventListener("click", function () {
                input.click();
            });
        }

        input.addEventListener("change", function () {
            if (input.files[0]) startScan(input.files[0]);
        });

        reset.addEventListener("click", function () {
            scanRequest += 1;
            input.value = "";
            dropCard.hidden = false;
            preview.hidden = true;
            detectedPanel.hidden = true;
            unmatchedPanel.hidden = true;
            ocrTextPanel.hidden = true;
            reset.hidden = true;
            detectedList.innerHTML = "";
            unmatchedList.innerHTML = "";
            ocrText.textContent = "";
            ocrProvider.textContent = "";
            previewFrame.innerHTML = '<span class="icon icon-file"></span>';
            announce("Scanner reset. Choose a prescription to scan.");
        });

        function updateConfirmSummary() {
            const summary = document.getElementById("confirmSummary");
            if (!summary) return;
            const rows = detectedList.querySelectorAll("[data-detected]");
            const confirmed = detectedList.querySelectorAll("[data-detected].confirmed");
            summary.hidden = rows.length === 0;
            summary.textContent = confirmed.length + " of " + rows.length + " confirmed. Check each one against the paper prescription.";
        }

        function addDetected(item, confirmed) {
            const empty = detectedList.querySelector(".empty-state");
            if (empty) empty.remove();
            detectedList.insertAdjacentHTML("beforeend", renderDetectedMedicine(item, confirmed));
            detectedPanel.hidden = false;
            updateConfirmSummary();
        }

        function replaceDetected(row, item) {
            row.insertAdjacentHTML("afterend", renderDetectedMedicine(item, true));
            row.remove();
            updateConfirmSummary();
        }

        async function runCorrection(form) {
            const input = form.querySelector("input");
            const results = form.parentElement.querySelector("[data-correct-results]");
            const query = input.value.trim();
            if (!query) return;
            results.innerHTML = '<small>Searching…</small>';
            const response = await fetchJson("/api/search?q=" + encodeURIComponent(query));
            const rows = (response && response.data) || [];
            if (!rows.length) {
                results.innerHTML = '<small>No catalog medicine found for "' + escapeHtml(query) + '".</small>';
                announce("No catalog medicine found for " + query + ".");
                return;
            }
            results.innerHTML = rows.slice(0, 5).map(function (row) {
                return scanChip(registerCandidate({
                    medicine_id: row.id,
                    name: row.medicine_name,
                    brand: row.brand_name,
                    strength: row.strength,
                    dosage_form: row.dosage_form,
                    price: row.price,
                    prescription_required: row.prescription_required,
                    matched_text: query,
                    match_type: "user",
                    source_line: form.dataset.sourceLine || ""
                }), row.medicine_name + (row.strength ? " · " + row.strength : ""), null);
            }).join("");
            announce(Math.min(rows.length, 5) + " catalog options found. Choose the one on the prescription.");
        }

        function handleScanClick(event) {
            const pick = event.target.closest("[data-pick]");
            if (pick) {
                const item = Object.assign({}, scanCandidates[pick.dataset.pick] || {});
                if (!item.medicine_id && item.query) {
                    window.location.href = "/search?q=" + encodeURIComponent(item.query);
                    return;
                }
                item.match_type = "user";
                const detectedRow = pick.closest("[data-detected]");
                const unmatchedRow = pick.closest("[data-unmatched]");
                if (detectedRow) {
                    item.source_line = item.source_line || detectedRow.dataset.sourceLine || "";
                    replaceDetected(detectedRow, item);
                } else {
                    if (unmatchedRow) {
                        item.source_line = item.source_line || unmatchedRow.dataset.sourceLine || "";
                        unmatchedRow.remove();
                        if (!unmatchedList.querySelector("[data-unmatched]")) unmatchedPanel.hidden = true;
                    }
                    addDetected(item, true);
                }
                announce((item.name || "Medicine") + " confirmed.");
                return;
            }

            const confirm = event.target.closest("[data-confirm-detected]");
            if (confirm) {
                const row = confirm.closest("[data-detected]");
                const on = !row.classList.contains("confirmed");
                row.classList.toggle("confirmed", on);
                confirm.textContent = on ? "Confirmed ✓" : "Confirm";
                confirm.setAttribute("aria-pressed", on ? "true" : "false");
                updateConfirmSummary();
                announce((row.dataset.name || "Medicine") + (on ? " confirmed." : " no longer confirmed."));
                return;
            }

            const change = event.target.closest("[data-change-detected]");
            if (change) {
                const row = change.closest("[data-detected], [data-unmatched]");
                const panel = row.querySelector("[data-correct-panel]");
                panel.hidden = !panel.hidden;
                if (!panel.hidden) {
                    const input = panel.querySelector("input");
                    input.focus();
                    input.select();
                }
                return;
            }

            const remove = event.target.closest("[data-remove-detected]");
            if (remove) {
                const row = remove.closest("[data-detected]");
                if (row) row.remove();
                if (!detectedList.querySelector("[data-detected]")) {
                    detectedList.innerHTML = emptyState("No medicines left", "Scan another prescription or search manually.");
                }
                updateConfirmSummary();
            }
        }

        function handleScanSubmit(event) {
            const form = event.target.closest("[data-correct-form]");
            if (!form) return;
            event.preventDefault();
            runCorrection(form);
        }

        [detectedList, unmatchedList].forEach(function (list) {
            list.addEventListener("click", handleScanClick);
            list.addEventListener("submit", handleScanSubmit);
        });

        function showExtractedText(text, provider) {
            if (!text) {
                ocrTextPanel.hidden = true;
                return;
            }
            const label = String(provider || "")
                .split("+")
                .map(function (name) { return ocrProviderLabels[name] || name; })
                .filter(Boolean)
                .join(" + ");
            ocrText.textContent = text;
            ocrProvider.textContent = label ? " · " + label : "";
            ocrTextPanel.hidden = false;
        }

        async function startScan(file) {
            const requestId = ++scanRequest;
            dropCard.hidden = true;
            preview.hidden = false;
            detectedPanel.hidden = true;
            unmatchedPanel.hidden = true;
            ocrTextPanel.hidden = true;
            reset.hidden = true;
            previewFrame.classList.add("scanning");
            setText("scanStateLabel", "Scanning…");
            setText("scanTitle", "Reading your prescription");
            setText("scanCopy", "Reading the prescription and matching the catalog.");
            announce("Scanning the prescription and matching the catalog.");

            if (file.type.startsWith("image/")) {
                const url = URL.createObjectURL(file);
                previewFrame.innerHTML = '<img src="' + url + '" alt="Prescription preview">';
            } else {
                previewFrame.innerHTML = '<span class="icon icon-file"></span><small>' + escapeHtml(file.name) + '</small>';
            }

            const formData = new FormData();
            formData.append("file", file);
            const response = await fetchJson("/api/ocr", { method: "POST", body: formData });
            if (requestId !== scanRequest) return;

            previewFrame.classList.remove("scanning");
            reset.hidden = false;
            if (!response || response.success === false) {
                setText("scanStateLabel", "Not readable");
                setText("scanTitle", "Could not read this prescription");
                setText("scanCopy", (response && response.message) || "The OCR service did not respond. Try a clearer image or search manually.");
                announce("Could not read this prescription. " + ((response && response.message) || "Try a clearer image or search manually."));
                showExtractedText(response && response.text, response && response.provider);
                return;
            }

            setText("scanStateLabel", "Scan complete");
            setText("scanTitle", response.count ? "Medicines detected" : "No catalog match found");
            setText("scanCopy", (response.warning ? response.warning + " " : "") + (response.message || "Review the detected items below."));

            const items = response.data || [];
            scanCandidates = {};
            detectedList.innerHTML = items.length
                ? items.map(function (item) { return renderDetectedMedicine(item, false); }).join("")
                : emptyState("No medicines matched", "Check the printed lines below or search manually.");
            detectedPanel.hidden = false;
            updateConfirmSummary();

            const unmatched = response.unmatched_lines || [];
            unmatchedList.innerHTML = unmatched.map(renderUnmatchedLine).join("");
            unmatchedPanel.hidden = unmatched.length === 0;
            showExtractedText(response.text, response.provider);
            announce((items.length ? items.length + (items.length === 1 ? " medicine matched" : " medicines matched") : "No medicines matched") +
                (unmatched.length ? " and " + unmatched.length + (unmatched.length === 1 ? " printed line not matched." : " printed lines not matched.") : "."));
        }
    }

    function setupDiseasePage() {
        const list = document.getElementById("diseaseList");
        const detail = document.getElementById("diseaseDetail");
        const input = document.getElementById("diseaseSearchInput");
        const form = document.getElementById("diseaseSearchForm");
        const status = document.getElementById("diseaseStatus");
        if (!list || !detail) return;

        let diseases = [];
        let savedTopics = 0;
        let active = null;
        let requestId = 0;
        let listRequestId = 0;

        list.innerHTML = '<p class="empty-copy">Loading conditions…</p>';
        fetchJson("/api/disease").then(function (apiData) {
            diseases = apiData && apiData.success && Array.isArray(apiData.all) ? apiData.all : [];
            savedTopics = apiData && apiData.saved_topics ? Number(apiData.saved_topics.count) || 0 : 0;
            if (!diseases.length) {
                list.innerHTML = '<p class="empty-copy">Condition guidance could not be loaded. Please refresh the page.</p>';
                announce("Condition guidance could not be loaded.");
                return;
            }
            const initial = new URLSearchParams(window.location.search).get("q");
            if (initial && input) {
                input.value = initial;
                filterList();
                lookUp();
                return;
            }
            showDisease(diseases[0]);
            renderDiseaseList(diseases);
            announce(diseases.length + " detailed guides" +
                (savedTopics ? " and " + savedTopics + " MedlinePlus topics" : "") + " available.");
        });

        // Live suggestions under the search box: curated guides, saved topics and related spellings.
        const suggest = document.getElementById("diseaseSuggest");
        let suggestItems = [];
        let suggestIndex = -1;
        let suggestRequestId = 0;

        function closeSuggest() {
            if (!suggest) return;
            suggest.hidden = true;
            suggest.innerHTML = "";
            suggestItems = [];
            suggestIndex = -1;
            if (input) input.setAttribute("aria-expanded", "false");
        }

        function paintSuggest() {
            if (!suggest) return;
            suggest.innerHTML = suggestItems.map(function (item, i) {
                return '<li role="option" id="suggest-' + i + '" data-index="' + i + '" aria-selected="' + (i === suggestIndex) + '"' +
                    (i === suggestIndex ? ' class="active"' : '') + '><strong>' + escapeHtml(item.name) + '</strong>' +
                    '<small>' + escapeHtml(item.category || "") + '</small></li>';
            }).join("");
            suggest.hidden = !suggestItems.length;
            if (input) {
                input.setAttribute("aria-expanded", String(!!suggestItems.length));
                if (suggestIndex >= 0) input.setAttribute("aria-activedescendant", "suggest-" + suggestIndex);
                else input.removeAttribute("aria-activedescendant");
            }
        }

        const loadSuggestions = debounce(async function (query) {
            const mine = ++suggestRequestId;
            const response = await fetchJson("/api/disease/search?q=" + encodeURIComponent(query));
            if (mine !== suggestRequestId || query !== currentQuery()) return;
            suggestItems = response && response.success && Array.isArray(response.data) ? response.data.slice(0, 8) : [];
            suggestIndex = -1;
            paintSuggest();
            if (suggestItems.length) announce(suggestItems.length + " suggestions. Use the arrow keys to choose.");
        }, 150);

        function chooseSuggestion(item) {
            if (!item) return;
            const siblings = suggestItems.slice();
            closeSuggest();
            if (input) input.value = item.name;
            suggestRequestId++;
            listRequestId++;
            active = item.id;
            renderDiseaseList(siblings, item.name);
            const curated = diseases.find((x) => x.id === item.id);
            if (curated) {
                showDisease(curated);
                announce("Showing guidance for " + curated.name + ".");
            } else {
                openById(item.id);
            }
        }

        if (suggest) {
            suggest.addEventListener("mousedown", function (event) {
                const li = event.target.closest("li[data-index]");
                if (!li) return;
                event.preventDefault();
                chooseSuggestion(suggestItems[Number(li.dataset.index)]);
            });
        }
        if (input) {
            input.addEventListener("input", function () {
                const query = currentQuery();
                if (query.length < 2) {
                    suggestRequestId++;
                    closeSuggest();
                } else {
                    loadSuggestions(query);
                }
            });
            input.addEventListener("keydown", function (event) {
                if (!suggestItems.length) return;
                if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                    event.preventDefault();
                    const step = event.key === "ArrowDown" ? 1 : -1;
                    suggestIndex = (suggestIndex + step + suggestItems.length + 1) % (suggestItems.length + 1);
                    if (suggestIndex === suggestItems.length) suggestIndex = -1;
                    paintSuggest();
                } else if (event.key === "Enter" && suggestIndex >= 0) {
                    event.preventDefault();
                    chooseSuggestion(suggestItems[suggestIndex]);
                } else if (event.key === "Escape") {
                    closeSuggest();
                }
            });
            input.addEventListener("blur", function () { setTimeout(closeSuggest, 120); });
        }

        if (input) input.addEventListener("input", filterList);
        if (form) {
            form.addEventListener("submit", function (event) {
                event.preventDefault();
                suggestRequestId++;
                closeSuggest();
                lookUp();
            });
        }

        list.addEventListener("click", function (event) {
            const button = event.target.closest("button");
            if (!button) return;
            if (button.dataset.lookup) {
                lookUp();
                return;
            }
            const d = diseases.find((x) => x.id === button.dataset.id);
            if (d) {
                showDisease(d);
                list.querySelectorAll("button").forEach((b) => b.classList.toggle("active", b === button));
                announce("Showing guidance for " + d.name + ".");
            } else if (button.dataset.id) {
                list.querySelectorAll("button").forEach((b) => b.classList.toggle("active", b === button));
                openById(button.dataset.id);
            }
        });

        detail.addEventListener("click", function (event) {
            const button = event.target.closest("[data-show-id]");
            if (!button) return;
            const d = diseases.find((x) => x.id === button.dataset.showId);
            if (!d) {
                openById(button.dataset.showId);
                return;
            }
            if (d) {
                if (input) input.value = "";
                showDisease(d);
                renderDiseaseList(diseases);
                announce("Showing guidance for " + d.name + ".");
            }
        });

        function currentQuery() {
            return input ? input.value.trim().toLowerCase().replace(/\s+/g, " ") : "";
        }

        // Mirrors match_tier() in backend/disease_service.py.
        function matchTier(d, query) {
            if (!query) return 9;
            const keywords = Array.isArray(d.keywords) ? d.keywords : [];
            const name = String(d.name || "").toLowerCase();
            if (d.id === query || name === query || keywords.indexOf(query) >= 0) return 0;
            const nameWords = name.match(/[a-z0-9']+/g) || [];
            const queryWords = query.match(/[a-z0-9']+/g) || [];
            if ((queryWords.length && queryWords.every((w) => nameWords.indexOf(w) >= 0))
                || keywords.some((k) => k.indexOf(query) === 0)) return 1;
            const startsWord = new RegExp("\\b" + query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
            if (startsWord.test(name) || startsWord.test(String(d.category || "").toLowerCase())
                || keywords.some((k) => startsWord.test(k))) return 2;
            if ((d.symptoms || []).some((sym) => startsWord.test(String(sym).toLowerCase()))) return 3;
            return null;
        }

        function matchingDiseases(query) {
            return diseases
                .map((d, i) => ({ d: d, i: i, tier: matchTier(d, query) }))
                .filter((x) => x.tier !== null)
                .sort((x, y) => x.tier - y.tier || x.i - y.i)
                .map((x) => x.d);
        }

        // The list shows curated guides at once, then adds saved MedlinePlus topics from the server.
        const loadSavedMatches = debounce(async function (query) {
            const mine = ++listRequestId;
            const response = await fetchJson("/api/disease/search?q=" + encodeURIComponent(query));
            if (mine !== listRequestId || query !== currentQuery()) return;
            const items = response && response.success && Array.isArray(response.data) ? response.data : [];
            if (!items.length) return;
            const local = matchingDiseases(query);
            const shown = new Set(local.map((d) => d.id));
            const merged = local.concat(items.filter((x) => !shown.has(x.id)));
            renderDiseaseList(merged, query);
            announce(merged.length + (merged.length === 1 ? " condition matches." : " conditions match."));
        }, 200);

        async function openById(id) {
            const mine = ++requestId;
            active = id;
            detail.innerHTML = '<article class="disease-hero"><p class="subline">Loading…</p></article>';
            const response = await fetchJson("/api/disease?id=" + encodeURIComponent(id));
            if (mine !== requestId) return;
            if (response && response.success && response.data) {
                showDisease(response.data, response.matches);
                announce("Showing guidance for " + response.data.name + ".");
            }
        }

        function filterList() {
            const query = currentQuery();
            const matches = matchingDiseases(query);
            renderDiseaseList(matches, query);
            if (query) loadSavedMatches(query);
            if (query) {
                announce(matches.length
                    ? matches.length + (matches.length === 1 ? " condition matches." : " conditions match.")
                    : "No guide in the list. Press Enter to look it up.");
            }
        }

        async function lookUp() {
            const query = currentQuery();
            if (!query) return;
            // Strong curated matches (name or keyword) are answered here; anything weaker asks the
            // server, which may hold a saved MedlinePlus topic with that exact title.
            const local = matchingDiseases(query);
            if (local.length && matchTier(local[0], query) <= 1 && !/(pain|ache|aches|problem|trouble)/.test(query) && query !== "weakness") {
                showDisease(local[0]);
                renderDiseaseList(local, query);
                announce("Showing guidance for " + local[0].name + ".");
                return;
            }
            const mine = ++requestId;
            active = null;
            detail.innerHTML = '<article class="disease-hero"><p class="subline">Looking up “' + escapeHtml(query) + '”…</p></article>';
            announce("Looking up " + query + ".");
            const response = await fetchJson("/api/disease?q=" + encodeURIComponent(query));
            if (mine !== requestId) return;
            if (response && response.success && response.data) {
                showDisease(response.data, response.matches);
                announce(response.data.ai_generated
                    ? "Showing AI-generated general information for " + response.data.name + "."
                    : "Showing guidance for " + response.data.name + ".");
                return;
            }
            if (local.length) {
                showDisease(local[0]);
                renderDiseaseList(local, query);
                announce("Showing guidance for " + local[0].name + ".");
                return;
            }
            renderNoGuide(query);
            announce("We don't have a guide for " + query + " yet.");
        }

        function renderNoGuide(query) {
            const popular = ["common_cold", "viral_fever", "headache", "allergy", "gerd", "diarrhea"]
                .map((id) => diseases.find((d) => d.id === id)).filter(Boolean);
            detail.innerHTML =
                '<article class="disease-hero">' +
                '<h2>We don’t have a guide for “' + escapeHtml(query) + '” yet</h2>' +
                '<p class="subline">We searched ' + diseases.length + ' detailed guides' + (savedTopics ? ' and ' + savedTopics + ' MedlinePlus health topics' : '') +
                '. Try another name for the condition, pick one from the list, or ask a doctor or pharmacist about your symptoms.</p>' +
                '<div class="badge-row disease-chips">' + popular.map((d) =>
                    '<button type="button" class="badge" data-show-id="' + escapeHtml(d.id) + '">' + escapeHtml(d.name) + '</button>').join("") +
                '</div></article>';
        }

        function renderDiseaseList(items, query) {
            list.innerHTML = items.map(function (d) {
                return '<button type="button" class="' + (d.id === active ? "active" : "") + '" data-id="' + escapeHtml(d.id) + '">' +
                    '<strong>' + escapeHtml(d.name) + '</strong><small>' + escapeHtml(d.category) + ' | ' +
                    escapeHtml(d.severity || (d.source === "MedlinePlus" ? "MedlinePlus topic" : "Guide")) + '</small></button>';
            }).join("") || (query
                ? '<p class="empty-copy">No guide in the list for “' + escapeHtml(query) + '”.</p>' +
                  '<button type="button" class="btn btn-outline btn-block" data-lookup="1">Look it up</button>'
                : '<p class="empty-copy">No matching conditions.</p>');
        }

        function showDisease(d, matches) {
            active = d.id;
            const ai = !!d.ai_generated;
            const hasRelief = Array.isArray(d.relief) && d.relief.length > 0;
            const sections = Array.isArray(d.sections) ? d.sections : [];
            // Conditions with no catalog medicines get one clear line next to the hospital button.
            const noOtc = !hasRelief;
            const customNote = !hasRelief && d.medicine_note && d.medicine_note !== NO_OTC_NOTE;
            detail.innerHTML =
                emergencyBanner(d.emergency_contacts, d.hospital_map, noOtc) +
                '<article class="disease-hero">' +
                '<div class="badge-row"><span class="badge">' + escapeHtml(d.category || "Guidance") + '</span><span class="badge secondary">' + escapeHtml(d.severity || "Info") + '</span></div>' +
                '<h2>' + escapeHtml(d.name || "Disease Guidance") + '</h2>' +
                (ai ? '<p class="subline ai-note"><strong>AI-generated general information.</strong> Written by Gemini AI, not reviewed by a doctor, and may be incomplete or wrong.</p>' : '') +
                (d.summary ? '<p class="subline">' + escapeHtml(d.summary) + '</p>' : '') +
                (Array.isArray(d.also_called) && d.also_called.length
                    ? '<p class="subline also-called">Also called: ' + escapeHtml(d.also_called.join(", ")) + '</p>' : '') +
                sourceLine(d) +
                '<div class="alert-box"><span class="icon icon-shield"></span><div><strong>When to get urgent help</strong><p>' + escapeHtml(d.emergency || "Consult a doctor for urgent or worsening symptoms.") + '</p></div></div>' +
                careNote(d.care_note) +
                (d.emergency_contacts ? '' : hospitalButton(d.hospital_map, noOtc)) +
                '</article>' +
                (sections.length ? topicSections(sections) :
                    '<div class="disease-panels">' +
                    panel("Symptoms", "activity", d.symptoms) +
                    panel("Causes", "heart", d.causes) +
                    panel("Lifestyle", "stethoscope", d.lifestyle) +
                    panel("Diet", "plus", d.diet) +
                    '</div>') +
                sourcedPanel("When to see a doctor", "shield", d.see_doctor, "see-doctor") +
                sourcedPanel("Prevention", "heart", d.prevention, "prevention") +
                otherMatches(matches) +
                (noOtc && !customNote ? '' :
                    '<section class="info-panel related-medicines" id="relatedMedicines">' +
                    relatedHeading() +
                    (hasRelief ? '<p class="empty-copy">Loading catalog products…</p>' : relatedNote(d.medicine_note)) +
                    '</section>');
            if (hasRelief) loadRelated(d);
        }

        // Red call-now banner with tap-to-call numbers, shown for urgent conditions and searches.
        const NO_OTC_NOTE = "No over-the-counter medicine is suggested for this condition. Please see a doctor.";

        function noOtcLine(show) {
            return '<p class="no-otc-note" id="noOtcNote"' + (show ? '' : ' hidden') + '>' + escapeHtml(NO_OTC_NOTE) + '</p>';
        }

        function hospitalButton(map, noOtc) {
            if (!map || !/^https:\/\//.test(map.url || "")) return '';
            return '<div class="hospital-action"><a class="btn btn-outline" href="' + escapeHtml(map.url) +
                '" target="_blank" rel="noopener noreferrer"><span class="icon icon-map"></span> Find a hospital near me</a>' +
                '<small>Opens Google Maps. Call ahead to check availability.</small>' + noOtcLine(noOtc) + '</div>';
        }

        // "When to see a doctor" and "Prevention": only text saved from the source, omitted when there is none.
        function sourcedPanel(title, icon, sections, cls) {
            if (!Array.isArray(sections) || !sections.length) return '';
            const body = sections.map(function (section) {
                return (section.heading ? '<h4>' + escapeHtml(section.heading) + '</h4>' : '') +
                    (section.blocks || []).map(function (block) {
                        if (Array.isArray(block.ul)) {
                            return '<ul>' + block.ul.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") + '</ul>';
                        }
                        return block.p ? '<p>' + escapeHtml(block.p) + '</p>' : '';
                    }).join("");
            }).join("");
            return '<section class="info-panel sourced-panel ' + cls + '"><h3><span class="icon icon-' + icon + '"></span>' +
                escapeHtml(title) + '</h3>' + body + '</section>';
        }

        function emergencyBanner(info, map, noOtc) {
            if (!info || !Array.isArray(info.numbers) || !info.numbers.length) return '';
            return '<section class="emergency-banner" role="alert" aria-label="Emergency contacts">' +
                '<div class="emergency-banner-head"><span class="icon icon-shield"></span><div>' +
                '<strong>' + escapeHtml(info.title || "This may be an emergency") + '</strong>' +
                '<p>' + escapeHtml(info.call_now || "Call now.") + '</p></div></div>' +
                '<div class="emergency-numbers">' + info.numbers.map(function (n) {
                    const digits = String(n.number).replace(/\D/g, "");
                    return '<a class="emergency-call" href="tel:' + digits + '"><b>Call ' + escapeHtml(digits) + '</b><small>' +
                        escapeHtml(n.label || "") + '</small></a>';
                }).join("") + '</div>' +
                (map && /^https:\/\//.test(map.url || "")
                    ? '<a class="emergency-hospital" href="' + escapeHtml(map.url) + '" target="_blank" rel="noopener noreferrer">' +
                      '<span class="icon icon-map"></span> Find a hospital near me</a>' : '') +
                (noOtc ? '<p class="no-otc-note on-red" id="noOtcNote">' + escapeHtml(NO_OTC_NOTE) + '</p>' : '') +
                (info.note ? '<p class="emergency-note">' + escapeHtml(info.note) + '</p>' : '') +
                '</section>';
        }

        function sourceLine(d) {
            const src = d.source;
            if (!src) {
                return d.ai_generated ? '<p class="source-line">Source: Gemini AI (not reviewed by a doctor)</p>' : '';
            }
            const link = (url, label) => /^https:\/\//.test(url || "")
                ? '<a href="' + escapeHtml(url) + '" target="_blank" rel="noopener noreferrer">' + escapeHtml(label) + '</a>'
                : escapeHtml(label);
            return '<p class="source-line">Source: ' + link(src.url, src.name) +
                (src.edition ? ' (saved copy, ' + escapeHtml(src.edition) + ')' : '') +
                (src.credit ? '. ' + escapeHtml(src.credit) : '.') +
                (src.more_url ? ' Read more: ' + link(src.more_url, (src.more_name || "this topic") + " on MedlinePlus") + '.' : '') +
                '</p>';
        }

        function topicSections(sections) {
            return '<div class="topic-sections">' + sections.map(function (section) {
                return '<article class="info-panel topic-section">' +
                    (section.heading ? '<h3>' + escapeHtml(section.heading) + '</h3>' : '') +
                    (section.blocks || []).map(function (block) {
                        if (Array.isArray(block.ul)) {
                            return '<ul>' + block.ul.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") + '</ul>';
                        }
                        return block.p ? '<p>' + escapeHtml(block.p) + '</p>' : '';
                    }).join("") +
                    '</article>';
            }).join("") + '</div>';
        }

        function otherMatches(matches) {
            if (!Array.isArray(matches) || !matches.length) return '';
            return '<section class="info-panel other-matches"><h3>Related conditions</h3><div class="badge-row disease-chips">' +
                matches.map((m) => '<button type="button" class="badge secondary" data-show-id="' + escapeHtml(m.id) + '">' +
                    escapeHtml(m.name) + '</button>').join("") + '</div></section>';
        }

        function relatedHeading() {
            return '<h3><span class="icon icon-activity"></span>Related medicines</h3>';
        }

        function relatedNote(note) {
            return '<p class="subline">' + escapeHtml(note || "Please ask a doctor or pharmacist.") + '</p>';
        }

        async function loadRelated(d) {
            const mine = d.id;
            const url = d.ai_generated
                ? "/api/disease/medicines?keys=" + encodeURIComponent(d.relief.join(","))
                : "/api/disease/medicines?id=" + encodeURIComponent(d.id);
            const response = await fetchJson(url);
            const box = document.getElementById("relatedMedicines");
            if (!box || active !== mine) return;
            const data = response && response.success ? response.data : null;
            if (!data || !data.groups || !data.groups.length) {
                // Nothing in the catalog for this condition: say so next to the hospital button instead.
                const line = document.getElementById("noOtcNote");
                if (line) line.hidden = false;
                box.remove();
                return;
            }
            box.innerHTML = relatedHeading() +
                '<p class="relief-note">' + escapeHtml(data.relief_note) + '</p>' +
                (data.note ? relatedNote(data.note) : '') +
                data.groups.map(function (group) {
                    return '<div class="relief-group"><h4>' + escapeHtml(group.label) + '</h4>' +
                        group.products.map(reliefCard).join("") + '</div>';
                }).join("") +
                '<p class="subline">' + escapeHtml(data.pharmacist_line) +
                ' Prices are recorded catalog prices, cheapest per unit first. Products with the same ingredients are not automatically interchangeable.</p>';
        }

        function reliefCard(item) {
            const m = normalizeMedicine(item);
            const rx = !!item.prescription_required;
            return '<a class="result-row card-hover relief-card" href="/medicine/' + encodeURIComponent(m.id) + '">' +
                medicineVisual(m, "medicine-visual", rx ? '<span class="rx-badge">Rx</span>' : '') +
                '<div><h3>' + escapeHtml(m.name) + '</h3><p>' + escapeHtml([m.composition, m.packSize].filter(Boolean).join(" · ")) + '</p>' +
                (rx ? '<p class="rx-line">Prescription required</p>' : '') + '</div>' +
                '<div class="price-row"><div><div class="price">' + priceLabel(m) + '</div><div class="mrp">' +
                (item.price_is_current ? priceProvenance(m) : 'Catalog price (unverified)') + '</div></div></div>' +
                '</a>';
        }

        function announce(text) {
            if (status) status.textContent = text;
        }
    }

    function setupAssistant() {
        const form = document.getElementById("assistantForm");
        const input = document.getElementById("assistantInput");
        const messages = document.getElementById("chatMessages");
        const suggestions = document.getElementById("chatSuggestions");
        if (!form || !input || !messages) return;

        form.addEventListener("submit", function (event) {
            event.preventDefault();
            send(input.value);
        });

        suggestions.addEventListener("click", function (event) {
            const button = event.target.closest("button");
            if (button) send(button.textContent);
        });

        document.querySelector("[data-new-chat]").addEventListener("click", function () {
            messages.innerHTML = '<div class="chat-row ai"><span class="avatar-icon icon icon-bot"></span><div class="bubble">Hi. I am your Med Finder assistant. Ask what a medicine contains or where to find same-composition options.</div></div>';
            suggestions.hidden = false;
        });

        async function send(text) {
            const value = (text || "").trim();
            if (!value) return;
            suggestions.hidden = true;
            messages.insertAdjacentHTML("beforeend", chatBubble("user", value));
            input.value = "";
            messages.insertAdjacentHTML("beforeend", '<div class="chat-row ai typing-row"><span class="avatar-icon icon icon-bot"></span><div class="bubble">Thinking…</div></div>');
            messages.scrollTop = messages.scrollHeight;

            const response = await fetchJson("/api/assistant", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: value })
            });
            const typing = messages.querySelector(".typing-row");
            if (typing) typing.remove();
            const reply = response && response.success
                ? (response.reply || response.data || "I found a response from the assistant service.")
                : "The AI assistant is not available in this build yet. Please use medicine search for database-backed results.";
            messages.insertAdjacentHTML("beforeend", chatBubble("ai", String(reply)));
            messages.scrollTop = messages.scrollHeight;
        }
    }

    function renderMedicineCard(item) {
        const m = normalizeMedicine(item);
        return '<div class="medicine-card-wrapper">' +
            '<a class="medicine-card card-hover" href="/medicine/' + encodeURIComponent(m.id) + '">' +
            medicineVisual(m, "medicine-visual",
                (m.rx ? '<span class="rx-badge">Rx</span>' : '') +
                '<span class="form-badge">' + escapeHtml(m.form || "Medicine") + '</span>') +
            '<div class="medicine-body">' +
            '<small>' + escapeHtml(m.brand) + '</small>' +
            '<h3>' + escapeHtml(m.name) + '</h3>' +
            (m.manufacturer ? '<small>' + escapeHtml(m.manufacturer) + '</small>' : '') +
            '<div class="medicine-meta">' + metaChips(m) + '</div>' +
            '<div class="price-row"><div><div class="price' + (m.price ? '' : ' price-missing') + '">' + priceLabel(m) + '</div><div class="mrp">' + priceProvenance(m) + '</div></div><span class="view-pill">View</span></div>' +
            '</div></a>' +
            '<button class="btn btn-outline btn-compare" type="button" data-compare-id="' + m.id + '" onclick="event.preventDefault(); showComparison(' + m.id + ', \'' + escapeHtml(m.name).replace(/'/g, "\\'") + '\')"><span class="icon icon-shuffle"></span> Compare Prices</button>' +
            '</div>';
    }

    function renderMedicineRow(item) {
        const m = normalizeMedicine(item);
        return '<a class="result-row card-hover" href="/medicine/' + encodeURIComponent(m.id) + '">' +
            medicineVisual(m, "medicine-visual", "") +
            '<div><h3>' + escapeHtml(m.name) + '</h3><p>' + escapeHtml([m.brand, m.strength, m.packSize].filter(Boolean).join(" · ")) + '</p></div>' +
            '<div class="price-row"><div><div class="price' + (m.price ? '' : ' price-missing') + '">' + priceLabel(m) + '</div><div class="mrp">' + priceProvenance(m) + '</div></div></div>' +
            '</a>';
    }

    function renderMedicineDetail(item) {
        const m = normalizeMedicine(item);
        return '<section class="panel glass detail-visual">' +
            medicineVisual(m, "medicine-art", m.rx ? '<span class="rx-badge">Prescription</span>' : '') +
            '<div class="detail-price-panel"><div class="price' + (m.price ? '' : ' price-missing') + '">' + priceLabel(m) + '</div><div class="mrp">' + priceProvenance(m) + '</div>' +
            (listingLabel(m) ? '<div class="listing-label">' + escapeHtml(listingLabel(m)) + '</div>' : '') + '</div>' +
            buyActions(item.buy_links, m) +
            '</section>' +
            '<section class="detail-main"><article class="panel surface-only detail-copy">' +
            '<div class="badge-row"><span class="badge">' + escapeHtml(m.category || "Medicine") + '</span><span class="badge secondary">' + escapeHtml(m.form || "Form") + '</span>' +
            (m.apiSource ? '<span class="badge secondary">Live catalog record</span>' : '') + '</div>' +
            '<h1>' + escapeHtml(m.name) + '</h1><p class="subline">' + escapeHtml(m.brand || "Brand") + (m.manufacturer ? ' | by ' + escapeHtml(m.manufacturer) : '') + '</p>' +
            (m.apiSource ? '<p class="subline">Added from the ' + escapeHtml(m.apiSource) + '.' + (Number(m.price) > 0 ? ' The price shown is the live listing price from that catalog.' : ' No price is recorded for this product.') + '</p>' : '') +
            '<dl class="field-grid"><div><dt>Strength</dt><dd>' + escapeHtml(m.strength || "-") + '</dd></div><div><dt>Form</dt><dd>' + escapeHtml(m.form || "-") + '</dd></div><div><dt>Composition</dt><dd>' + escapeHtml(m.composition || "-") + '</dd></div></dl>' +
            '</article>' +
            '<article class="ai-panel" id="detailSummary" aria-live="polite"><h2><span class="icon icon-shuffle"></span> Price summary</h2>' +
            '<p data-summary-text>Checking same-composition options and prices…</p></article>' +
            '</section>' +
            // Full width under the photo and the facts, so the comparison is easy to read.
            '<section class="cheaper-panel detail-cheaper" id="cheaperAlternatives" hidden></section>' +
            '<section class="detail-more">' +
            '<div class="detail-info-grid">' +
            usesCard(item.ingredient_uses, item.ingredient_uses_note) +
            careNote(item.care_note) +
            infoCard("Side Effects", "shield", ["Check the product label", "Report unusual reactions"]) +
            infoCard("Warnings", "heart", [m.rx ? "Prescription required" : "Follow label directions", "Consult a doctor before starting"]) +
            '</div>' +
            pharmacistQuestions() +
            '</section>';
    }

    // General questions only: nothing here is advice about this particular medicine.
    function pharmacistQuestions() {
        const questions = [
            "Does this option have the same ingredients, strength and form as my prescription?",
            "Is it all right for me to change brands, given my other medicines and health conditions?",
            "How and when should I take it, and for how long?",
            "Which side effects should I watch for, and when should I see a doctor?",
            "Is a Jan Aushadhi generic with the same composition available near me?",
            "How should I store it?"
        ];
        return '<article class="info-panel questions-panel"><h3><span class="icon icon-message"></span>Questions to ask your pharmacist</h3><ul>' +
            questions.map(function (q) { return '<li>' + escapeHtml(q) + '</li>'; }).join('') + '</ul></article>';
    }

    // Links out only: no order or payment happens in this app, and no stock is claimed.
    function buyActions(links, m) {
        links = links || {};
        const onemg = links.onemg;
        const map = links.pharmacy_map;
        if (!onemg && !map) return '';
        return '<div class="buy-actions">' +
            (onemg ? '<a class="btn btn-gradient btn-block" href="' + escapeHtml(onemg.url) + '" target="_blank" rel="noopener noreferrer">' +
                '<span class="icon icon-package"></span> Buy on 1mg</a>' : '') +
            (map ? '<a class="btn btn-outline btn-block" href="' + escapeHtml(map.url) + '" target="_blank" rel="noopener noreferrer">' +
                '<span class="icon icon-map"></span> Find a pharmacy near me</a>' : '') +
            '<p class="buy-note">' +
            (onemg ? (onemg.exact ? 'Opens this product on 1mg. ' : 'Opens 1mg search results for "' + escapeHtml(onemg.query) + '"; check the name and strength match. ') : '') +
            (m.rx ? 'A prescription is needed to buy this medicine. ' : '') +
            'Call the pharmacy to check stock.</p>' +
            '</div>';
    }

    // Plain-language uses of each recorded ingredient, from a fixed local list.
    // No reliable text for any ingredient: no box at all, rather than filler.
    // Fixed information text from the server (severe fever: a doctor may give IV fluids).
    function careNote(text) {
        if (!text) return '';
        return '<div class="alert-box care-note" role="note"><span class="icon icon-stethoscope"></span><div>' +
            '<strong>Severe fever: a doctor decides the treatment</strong><p>' + escapeHtml(text) + '</p></div></div>';
    }

    function usesCard(uses, note) {
        const known = (uses || []).filter(function (u) { return u && u.use; });
        if (!known.length) return '';
        const unknown = (uses || []).filter(function (u) { return u && !u.use; });
        const single = (uses || []).length === 1;
        return '<article class="info-panel uses-panel"><h3><span class="icon icon-plus"></span>Uses</h3><ul>' +
            known.map(function (u) {
                return '<li>' + (single ? '' : '<strong>' + escapeHtml(u.ingredient) + ':</strong> ') + escapeHtml(u.use) + '</li>';
            }).join('') +
            (unknown.length ? '<li>No summary for ' + escapeHtml(unknown.map(function (u) { return u.ingredient; }).join(', ')) + '.</li>' : '') +
            '</ul><p class="uses-note">' + escapeHtml(note || 'Ask your doctor or pharmacist.') + '</p></article>';
    }

    let scanCandidates = {};
    let scanCandidateSeq = 0;

    function registerCandidate(item) {
        scanCandidateSeq += 1;
        const key = "c" + scanCandidateSeq;
        scanCandidates[key] = item;
        return key;
    }

    function scoreText(item) {
        const parts = [];
        if (item.ocr_confidence != null) parts.push("Read confidence " + Math.round(item.ocr_confidence) + "%");
        if (item.match_score != null) parts.push("Name similarity " + Math.round(item.match_score) + "%");
        return parts.join(" · ");
    }

    function scanChip(key, label, score) {
        return '<button class="btn btn-outline btn-sm scan-chip" type="button" data-pick="' + key + '">' +
            escapeHtml(label) + (score != null ? ' <span class="chip-score">' + Math.round(score) + '%</span>' : '') + '</button>';
    }

    function suggestionChips(list, sourceLine) {
        return (list || []).map(function (entry) {
            const label = entry.name + (entry.medicine_id ? "" : " (search)");
            return scanChip(registerCandidate(Object.assign({}, entry, {
                match_score: entry.score,
                source_line: sourceLine
            })), label, entry.score);
        }).join("");
    }

    function correctPanel(query, sourceLine) {
        return '<div class="correct-panel" data-correct-panel hidden>' +
            '<form class="correct-form" data-correct-form data-source-line="' + escapeHtml(sourceLine || "") + '">' +
            '<label class="sr-only">Type the medicine name as written</label>' +
            '<input type="search" value="' + escapeHtml(query || "") + '" placeholder="Type the medicine name">' +
            '<button class="btn btn-gradient btn-sm" type="submit">Find</button></form>' +
            '<div class="scan-chips" data-correct-results></div></div>';
    }

    function renderDetectedMedicine(item, confirmed) {
        const name = item.name || item.medicine_name || "Detected medicine";
        const details = [item.strength, item.dosage_form].filter(Boolean).join(" · ");
        const dosage = item.dosage_text || "Dosage not detected - confirm on the prescription";
        const printed = item.source_line ? "Printed: " + item.source_line : "Printed line unavailable";
        const medicineId = item.medicine_id || item.id;
        const exact = item.match_type === "exact";
        const close = item.match_type === "possible";
        const user = item.match_type === "user";
        const strengthDiffers = item.strength_match === false;
        const lowRead = item.ocr_confidence != null && item.ocr_confidence < 70;
        const matchLabel = user ? "Chosen by you"
            : strengthDiffers ? "Possible match — check strength"
            : exact ? (lowRead ? "Name match — faint text" : "Name match")
            : close ? "Close match — verify" : "Possible match";
        const badgeClass = user ? "exact"
            : strengthDiffers ? "warning"
            : exact && !lowRead ? "exact" : close ? "possible" : "partial";
        const scores = scoreText(item);
        const alternatives = suggestionChips(item.alternatives, item.source_line);
        return '<div class="detected-item' + (confirmed ? ' confirmed' : '') + '" data-detected data-name="' + escapeHtml(name) + '" data-source-line="' + escapeHtml(item.source_line || "") + '">' +
            '<span class="feature-icon soft"><span class="icon icon-pill"></span></span>' +
            '<div class="min-grow"><strong>' + escapeHtml(name) + '</strong>' +
            (details ? '<small>' + escapeHtml(details) + '</small>' : '') +
            '<small>' + escapeHtml(dosage) + '</small>' +
            '<small class="ocr-source">' + escapeHtml(printed) + '</small>' +
            (scores ? '<small class="scan-scores">' + escapeHtml(scores) + '</small>' : '') +
            (alternatives ? '<div class="scan-chips"><small>Or did the prescription say:</small>' + alternatives + '</div>' : '') +
            correctPanel(item.matched_text || name, item.source_line) +
            '</div>' +
            '<div class="detected-actions">' +
            '<span class="match-badge ' + badgeClass + '">' + matchLabel + '</span>' +
            '<button class="btn btn-gradient btn-sm" type="button" data-confirm-detected aria-pressed="' + (confirmed ? 'true' : 'false') + '">' + (confirmed ? 'Confirmed ✓' : 'Confirm') + '</button>' +
            '<button class="btn btn-outline btn-sm" type="button" data-change-detected>Change</button>' +
            (medicineId ? '<a class="btn btn-outline btn-sm" href="/medicine/' + encodeURIComponent(medicineId) + '">View</a>' : '') +
            '<button class="btn btn-quiet btn-sm" type="button" data-remove-detected>Remove</button>' +
            '</div></div>';
    }

    function renderUnmatchedLine(item) {
        const printed = item.text || "Unreadable line";
        const query = item.query || printed;
        const chips = suggestionChips(item.suggestions, printed);
        const read = item.ocr_confidence != null ? " · Read confidence " + Math.round(item.ocr_confidence) + "%" : "";
        return '<div data-unmatched data-source-line="' + escapeHtml(printed) + '"><span class="feature-icon soft"><span class="icon icon-file"></span></span>' +
            '<div class="min-grow"><strong>' + escapeHtml(printed) + '</strong>' +
            '<small>' + (item.note ? escapeHtml(item.note) : chips ? 'Not sure which medicine this is. Tap the one written on the prescription.' : 'Not matched to a catalog medicine') + escapeHtml(read) + '</small>' +
            (chips ? '<div class="scan-chips">' + chips + '</div>' : '') +
            correctPanel(query, printed) +
            '</div>' +
            '<div class="detected-actions"><button class="btn btn-outline btn-sm" type="button" data-change-detected>Type it</button>' +
            '<a class="btn btn-outline btn-sm" href="/search?q=' + encodeURIComponent(query) + '">Search</a></div></div>';
    }

    function normalizeMedicine(item) {
        const price = Number(item.price || item.mrp || 0);
        return {
            id: item.id || item.medicine_id || "",
            name: item.medicine_name || item.name || "Unnamed medicine",
            brand: item.brand_name || item.brand || "Unknown brand",
            manufacturer: item.manufacturer || item.company || item.manufacturer_name || "",
            strength: item.strength || item.dosage_strength || "",
            form: item.dosage_form || item.form || item.packaging || "Medicine",
            composition: item.composition || item.generic_name || "",
            price: price,
            priceSource: item.price_source || "",
            priceCheckedAt: item.price_checked_at || "",
            packSize: item.pack_size || "",
            releaseType: item.release_type || "",
            category: item.medicine_category || item.category || "",
            imageUrl: item.image_url || "",
            apiSource: item.api_source || "",
            rx: String(item.prescription_required || item.rx || "").toLowerCase() === "true" || String(item.prescription_required || "").includes("Required")
        };
    }

    function priceLabel(medicine) {
        return medicine.price ? "Rs. " + escapeHtml(formatPrice(medicine.price)) : "Price not available";
    }

    function priceProvenance(medicine) {
        if (!medicine.price) {
            return medicine.category === "External"
                ? "Not listed in the Indian catalog"
                : "No price recorded";
        }
        const source = String(medicine.priceSource || "");
        const label = /pharmeasy/i.test(source) ? "PharmEasy price"
            : /aushadhi|pmbjp/i.test(source) ? "Jan Aushadhi price"
            : "Catalog price";
        const date = medicine.priceCheckedAt ? new Date(medicine.priceCheckedAt) : null;
        return date && !Number.isNaN(date.getTime())
            ? escapeHtml(label + " · checked " + dateFormatter.format(date))
            : escapeHtml(label + " (date unknown)");
    }

    // ---- Medicine pictures -------------------------------------------------
    // A real product photo only when the catalog row carries its own image URL.
    // Otherwise a drawing of the dosage form. Never a stock photo of another product.
    const SHARED_PLACEHOLDER_IMAGE = "hx2gxivwmeoxxxsc1hix";

    function formFamily(form) {
        const f = String(form || "").toLowerCase();
        if (/inhaler|respule|rotacap|spray|nebul/.test(f)) return "inhaler";
        if (/injection|infusion|vial|syringe|\bpen\b/.test(f)) return "injection";
        if (/drop/.test(f)) return "drops";
        if (/capsule|softgel/.test(f)) return "capsule";
        if (/tablet|lozenge|pastille/.test(f)) return "tablet";
        if (/syrup|suspension|solution|liquid|elixir|linctus|mouthwash|emulsion/.test(f)) return "liquid";
        if (/cream|gel|ointment|lotion|soap|shampoo|paste|balm|serum|wash/.test(f)) return "topical";
        if (/powder|sachet|granule/.test(f)) return "powder";
        return "other";
    }

    const FORM_GRADIENT = {
        tablet: "gradient-b", capsule: "gradient-e", liquid: "gradient-d", injection: "gradient-c",
        drops: "gradient-a", topical: "gradient-f", inhaler: "gradient-g", powder: "gradient-d", other: "gradient-a"
    };

    const SHADE = "rgba(15,23,42,0.18)";
    const FORM_ART = {
        tablet: '<circle cx="26" cy="28" r="15" fill="currentColor"/><path d="M15 28h22" stroke="' + SHADE + '" stroke-width="2.5" stroke-linecap="round"/>' +
            '<circle cx="44" cy="44" r="11" fill="currentColor" opacity=".75"/><path d="M36.5 36.5l15 15" stroke="' + SHADE + '" stroke-width="2.5" stroke-linecap="round"/>',
        capsule: '<g transform="rotate(-40 32 32)"><rect x="10" y="22" width="44" height="20" rx="10" fill="currentColor" opacity=".55"/>' +
            '<path d="M20 22h12v20H20a10 10 0 0 1 0-20Z" fill="currentColor"/></g>',
        liquid: '<rect x="25" y="6" width="14" height="7" rx="2" fill="currentColor"/>' +
            '<path d="M24 13h16v5l6 7v29a4 4 0 0 1-4 4H22a4 4 0 0 1-4-4V25l6-7Z" fill="currentColor"/>' +
            '<rect x="22" y="31" width="20" height="15" rx="2" fill="' + SHADE + '"/>',
        injection: '<g transform="rotate(45 32 32)"><rect x="26" y="14" width="12" height="28" rx="2" fill="currentColor"/>' +
            '<rect x="21" y="10" width="22" height="4" rx="2" fill="currentColor"/><rect x="30" y="3" width="4" height="7" fill="currentColor"/>' +
            '<rect x="30.5" y="42" width="3" height="5" fill="currentColor"/><rect x="31.3" y="47" width="1.4" height="12" fill="currentColor"/>' +
            '<path d="M28 22h4M28 28h4M28 34h4" stroke="' + SHADE + '" stroke-width="2"/></g>',
        drops: '<path d="M32 6S15 27 15 39a17 17 0 0 0 34 0C49 27 32 6 32 6Z" fill="currentColor"/>' +
            '<path d="M23 40a9 9 0 0 0 9 9" stroke="' + SHADE + '" stroke-width="3" fill="none" stroke-linecap="round"/>',
        topical: '<g transform="rotate(-30 32 32)"><path d="M19 14h26l-4 33H23Z" fill="currentColor"/>' +
            '<rect x="17" y="9" width="30" height="5" rx="1.5" fill="currentColor" opacity=".7"/>' +
            '<rect x="27" y="47" width="10" height="9" rx="2" fill="currentColor" opacity=".8"/>' +
            '<rect x="25" y="23" width="14" height="12" rx="2" fill="' + SHADE + '"/></g>',
        inhaler: '<path d="M26 6h12a3 3 0 0 1 3 3v27H23V9a3 3 0 0 1 3-3Z" fill="currentColor"/>' +
            '<path d="M16 36h28a3 3 0 0 1 3 3v13a3 3 0 0 1-3 3H19a3 3 0 0 1-3-3Z" fill="currentColor" opacity=".8"/>' +
            '<rect x="47" y="40" width="10" height="11" rx="2" fill="currentColor" opacity=".6"/>',
        powder: '<rect x="16" y="8" width="32" height="48" rx="3" fill="currentColor"/>' +
            '<path d="M16 15h32M16 49h32" stroke="' + SHADE + '" stroke-width="2" stroke-dasharray="3 3"/>' +
            '<circle cx="32" cy="32" r="7" fill="' + SHADE + '"/>'
    };
    FORM_ART.other = FORM_ART.capsule;

    function photoUrl(medicine) {
        const url = String(medicine.imageUrl || "");
        return /^https:\/\//.test(url) && url.indexOf(SHARED_PLACEHOLDER_IMAGE) === -1 ? url : "";
    }

    function photoTag(photo) {
        return '<img class="med-photo" src="' + escapeHtml(photo) + '" alt="" decoding="async" referrerpolicy="no-referrer"' +
            ' onload="this.parentNode.classList.add(\'has-photo\')" onerror="this.remove()">';
    }

    // A row without a photo asks the server once for a verified listing photo of the same product.
    let photoLookupTimer = null;
    const photoLookupDone = new Set();

    function schedulePhotoLookup() {
        if (photoLookupTimer) return;
        photoLookupTimer = setTimeout(async function () {
            photoLookupTimer = null;
            const ids = [];
            document.querySelectorAll("[data-photo-id]").forEach(function (node) {
                const id = node.getAttribute("data-photo-id");
                if (id && !photoLookupDone.has(id) && ids.indexOf(id) === -1 && ids.length < 24) ids.push(id);
            });
            if (!ids.length) return;
            ids.forEach(function (id) { photoLookupDone.add(id); });
            const data = await fetchJson("/api/medicine-images?ids=" + ids.join(","));
            const images = (data && data.images) || {};
            Object.keys(images).forEach(function (id) {
                const photo = photoUrl({ imageUrl: images[id] });
                if (!photo) return;
                document.querySelectorAll('[data-photo-id="' + id + '"]').forEach(function (node) {
                    node.removeAttribute("data-photo-id");
                    if (!node.querySelector(".med-photo")) node.insertAdjacentHTML("beforeend", photoTag(photo));
                });
            });
            // More rows than one request covers: ask again for the rest.
            const pending = Array.prototype.some.call(document.querySelectorAll("[data-photo-id]"), function (node) {
                return !photoLookupDone.has(node.getAttribute("data-photo-id"));
            });
            if (pending) schedulePhotoLookup();
        }, 400);
    }

    function medicineVisual(medicine, className, badges) {
        const family = formFamily(medicine.form);
        const photo = photoUrl(medicine);
        const lookup = !photo && /^\d+$/.test(String(medicine.id || ""));
        if (lookup) schedulePhotoLookup();
        // The drawing stays until the photo has actually loaded, so a slow or blocked image never leaves a blank box.
        return '<div class="' + className + ' ' + FORM_GRADIENT[family] + '"' +
            (lookup ? ' data-photo-id="' + escapeHtml(String(medicine.id)) + '"' : '') + '>' +
            badges +
            '<span class="med-art" aria-hidden="true"><svg viewBox="0 0 64 64">' + FORM_ART[family] + '</svg></span>' +
            (photo ? photoTag(photo) : '') +
            '</div>';
    }

    const ROUTE_LABEL = {
        "oral": "By mouth", "oral liquid": "By mouth", "injectable": "Injection", "topical": "On skin",
        "respiratory": "Inhaled", "external": "US catalog only"
    };

    function metaChips(medicine) {
        const route = ROUTE_LABEL[String(medicine.category || "").toLowerCase()];
        return [medicine.strength, medicine.packSize, route].filter(Boolean)
            .map((text) => '<span class="meta-chip">' + escapeHtml(text) + '</span>').join("");
    }

    function infoCard(title, icon, items) {
        return '<article class="info-panel"><h3><span class="icon icon-' + icon + '"></span>' + escapeHtml(title) + '</h3><ul>' +
            items.map((item) => '<li>' + escapeHtml(item) + '</li>').join("") + '</ul></article>';
    }

    function panel(title, icon, items) {
        return infoCard(title, icon, Array.isArray(items) ? items : []);
    }

    function chatBubble(role, text) {
        const icon = role === "user" ? "icon-message" : "icon-bot";
        return '<div class="chat-row ' + role + '">' +
            (role === "ai" ? '<span class="avatar-icon icon ' + icon + '"></span>' : '') +
            '<div class="bubble">' + (role === "ai" ? formatAssistantText(text) : escapeHtml(text)) + '</div>' +
            (role === "user" ? '<span class="avatar-icon icon ' + icon + '"></span>' : '') +
            '</div>';
    }

    // Escape first, then add only a fixed set of markup: **bold**, *italic*,
    // line breaks, and [label](/medicine/<id>) links to this app's detail pages.
    function formatAssistantText(text) {
        return escapeHtml(text)
            .replace(/\[([^\]\n]{1,120})\]\((\/medicine\/\d+)\)/g, '<a href="$2">$1</a>')
            .replace(/\[([^\]\n]{1,40})\]\(tel:(\d{3,5})\)/g, '<a class="tel-link" href="tel:$2">$1</a>')
            .replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>")
            .replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s.,;:!?)]|$)/g, "$1<em>$2</em>")
            .replace(/\n/g, "<br>");
    }

    async function fetchJson(url, options) {
        try {
            const response = await fetch(url, Object.assign({ cache: "no-store" }, options || {}));
            if (!response.ok) return null;
            return await response.json();
        } catch (error) {
            return null;
        }
    }

    function skeletonCards(count) {
        return Array.from({ length: count }, function () {
            return '<div class="medicine-card"><div class="medicine-visual skeleton-block"></div><div class="medicine-body"><div class="skeleton-block short"></div><div class="skeleton-block"></div><div class="skeleton-block short"></div></div></div>';
        }).join("");
    }

    function emptyState(title, copy) {
        return '<div class="empty-state panel surface-only"><span class="feature-icon"><span class="icon icon-search"></span></span><h2>' + escapeHtml(title) + '</h2><p>' + escapeHtml(copy) + '</p></div>';
    }

    function setText(id, text) {
        const el = document.getElementById(id);
        if (el) el.textContent = text;
    }

    const priceFormatter = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });
    const unitPriceFormatter = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const dateFormatter = new Intl.DateTimeFormat("en-IN", { day: "numeric", month: "short", year: "numeric" });
    const istDateTimeFormatter = new Intl.DateTimeFormat("en-IN", {
        day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata"
    });

    // "2026-11-27T07:59:54+00:00" -> "27 Nov 2026, 1:29 pm IST"
    function formatCheckedAt(value) {
        if (!value) return "just now";
        const parsed = new Date(value);
        return Number.isNaN(parsed.getTime()) ? "recently" : istDateTimeFormatter.format(parsed) + " IST";
    }

    function formatPrice(value) {
        const number = Number(value || 0);
        if (!number) return "-";
        return priceFormatter.format(number);
    }

    function formatUnitPrice(value) {
        return unitPriceFormatter.format(Number(value || 0));
    }

    // One sentence for the Jan Aushadhi box: which salt, which list date, and
    // that it is a generic of the same salt, not the brand shown beside it.
    function referenceNote(item) {
        const salt = item.composition || "the same ingredients and strength";
        const observed = formatDateValue(item.observed_at);
        const dated = observed ? "list dated " + observed : "list date not published";
        return "Government generic (Jan Aushadhi) price for " + salt + ", " + dated +
            ". A generic of the same salt, not the brand shown above. Your doctor or pharmacist decides on any switch.";
    }

    function formatDateValue(value) {
        if (!value) return "";
        const parsed = new Date(value);
        return Number.isNaN(parsed.getTime()) ? "" : dateFormatter.format(parsed);
    }

    function escapeHtml(value) {
        return String(value == null ? "" : value)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    function debounce(fn, wait) {
        let timeout;
        function debounced() {
            const args = arguments;
            clearTimeout(timeout);
            timeout = setTimeout(function () {
                timeout = null;
                fn.apply(null, args);
            }, wait);
        }
        debounced.cancel = function () {
            clearTimeout(timeout);
            timeout = null;
        };
        return debounced;
    }

    // Price Comparison Feature
    let modalReturnFocus = null;

    function focusableIn(container) {
        return Array.from(container.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'))
            .filter(function (element) { return element.offsetParent !== null; });
    }

    window.showComparison = async function(medicineId, medicineName) {
        // Create modal if it doesn't exist
        let modal = document.getElementById("comparisonModal");
        if (!modal) {
            modal = document.createElement("div");
            modal.id = "comparisonModal";
            modal.className = "comparison-modal";
            modal.setAttribute("role", "dialog");
            modal.setAttribute("aria-modal", "true");
            modal.setAttribute("aria-labelledby", "comparisonTitle");
            modal.innerHTML = '<div class="modal-overlay" aria-hidden="true" onclick="closeComparison()"></div>' +
                '<div class="modal-content panel glass">' +
                '<div class="modal-header">' +
                '<h2><span class="icon icon-shuffle"></span> <span id="comparisonTitle">Price Comparison</span></h2>' +
                '<button class="btn-close" onclick="closeComparison()" aria-label="Close"><span class="icon icon-x"></span></button>' +
                '</div>' +
                '<div class="modal-body" id="comparisonBody">Loading…</div>' +
                '</div>';
            document.body.appendChild(modal);
            modal.addEventListener("keydown", function (event) {
                if (event.key !== "Tab") return;
                const focusable = focusableIn(modal);
                if (!focusable.length) return;
                const first = focusable[0];
                const last = focusable[focusable.length - 1];
                if (event.shiftKey && document.activeElement === first) {
                    event.preventDefault();
                    last.focus();
                } else if (!event.shiftKey && document.activeElement === last) {
                    event.preventDefault();
                    first.focus();
                }
            });
        }

        // Show modal
        if (!modal.classList.contains("active")) {
            modalReturnFocus = document.activeElement;
        }
        modal.classList.add("active");
        document.body.style.overflow = "hidden";
        const closeButton = modal.querySelector(".btn-close");
        if (closeButton) closeButton.focus();

        // Update title
        document.getElementById("comparisonTitle").innerHTML = 'Alternatives for <strong>' + escapeHtml(medicineName) + '</strong>';

        // Fetch substitutes
        const body = document.getElementById("comparisonBody");
        body.innerHTML = '<div class="loading-state"><div class="spinner"></div><p>Checking verified alternatives…</p></div>';

        const responses = await Promise.all([
            fetchJson("/api/substitutes/" + encodeURIComponent(medicineId) + "?limit=10"),
            fetchJson("/api/live-alternatives/" + encodeURIComponent(medicineId) + "?limit=10"),
            fetchJson("/api/price-alternatives/" + encodeURIComponent(medicineId) + "?limit=10")
        ]);
        const data = responses[0];
        const liveApiData = responses[1];
        const livePriceData = responses[2];
        const renderLiveApiMatches = function () {
            // Restricted classes list nothing; failures and empty results stay quiet when other listings exist.
            if (liveApiData && liveApiData.restricted) return '';
            const matches = liveApiData && Array.isArray(liveApiData.matches) ? liveApiData.matches : [];
            if (!matches.length) return '';
            return '<section class="comparison-section live-api-section">' +
                '<details class="more-brands">' +
                '<summary><strong>' + matches.length + ' more brands with the same ingredients</strong> <span class="more-brands-hint">(no price available)</span></summary>' +
                '<p class="disclaimer">Same ingredients and strength. Ask your doctor or pharmacist before switching.</p>' +
                '<ul class="more-brands-list">' + matches.map(function (item) {
                    return '<li><strong>' + escapeHtml(item.medicine_name || 'Catalog medicine') + '</strong>' +
                        (item.manufacturer ? ' · ' + escapeHtml(item.manufacturer) : '') +
                        (item.pack_size ? ' · ' + escapeHtml(item.pack_size) : '') + '</li>';
                }).join('') + '</ul></details></section>';
        };
        const renderLivePriceMatches = function () {
            if (livePriceData && livePriceData.restricted) return '';
            if (!livePriceData || livePriceData.success === false) {
                if (hasOtherListings()) return '';
                return '<section class="comparison-section live-price-section"><h3>Live price comparison</h3><p>Current pharmacy prices could not be loaded right now. Try again later.</p></section>';
            }
            const listings = Array.isArray(livePriceData.matches) ? livePriceData.matches : [];
            if (!listings.length) return '<section class="comparison-section live-price-section"><h3>Live price comparison</h3><p>' + escapeHtml(livePriceData.message || 'No comparable current listings were found.') + '</p></section>';
            const hasSavingsComparison = Boolean(livePriceData.comparison_available && livePriceData.reference);
            const reference = livePriceData.reference;
            return '<section class="comparison-section live-price-section">' +
                '<h3>' + (hasSavingsComparison ? 'Cheaper same-ingredient listings' : 'Current same-ingredient listings') +
                ' <span class="count-badge">' + listings.length + '</span></h3>' +
                '<p class="disclaimer">' + (hasSavingsComparison
                    ? 'Live PharmEasy prices, same ingredients, strength and pack.'
                    : 'Live PharmEasy prices. Same ingredients and strength, but savings are not confirmed.') + '</p>' +
                (hasSavingsComparison ? '<p><strong>Reference listing:</strong> ' + escapeHtml(reference.medicine_name) +
                    ' · Rs. ' + formatPrice(reference.price) + ' · ' + escapeHtml(reference.pack_size || 'Pack unknown') + '</p>' : '') +
                '<div class="substitutes-list">' + listings.map(function (item) {
                    return '<article class="comparison-item substitute">' +
                        '<div class="comparison-header"><div class="flex-grow"><h4>' + escapeHtml(item.medicine_name || 'Pharmacy listing') + '</h4>' +
                        '<p>' + escapeHtml(item.manufacturer || item.brand_name || '') + '</p></div>' +
                        '<div class="comparison-price"><span class="price-large">Rs. ' + formatPrice(item.price) + '</span>' +
                        (item.savings_percent > 0 ? '<span class="savings-badge low">Save ' + Number(item.savings_percent).toFixed(0) + '%</span>' : '') +
                        '</div></div>' +
                        '<div class="comparison-details"><span class="badge">' + escapeHtml(item.pack_size || 'Pack unknown') + '</span>' +
                        (item.price_per_unit ? '<span class="badge secondary">' + escapeHtml(item.price_per_unit) + '</span>' : '') +
                        '<span class="comparison-source">' + escapeHtml(item.source || 'Pharmacy') + ' · checked ' + escapeHtml(formatCheckedAt(item.checked_at || livePriceData.checked_at)) + '</span>' +
                        (item.source_url ? '<a class="comparison-source" href="' + escapeHtml(item.source_url) + '" target="_blank" rel="noopener noreferrer">View listing</a>' : '') +
                        '</div></article>';
                }).join('') + '</div></section>';
        };

        const unverifiedMatches = data && Array.isArray(data.unverified_matches) ? data.unverified_matches : [];
        const sameComposition = data && Array.isArray(data.same_composition_alternatives) ? data.same_composition_alternatives : [];
        const sameOptions = data && Array.isArray(data.same_composition_options) ? data.same_composition_options : [];
        const referenceOptions = data && Array.isArray(data.reference_price_options) ? data.reference_price_options.filter(function (item) {
            return Number(item.price || 0) > 0;
        }) : [];
        const sameIds = new Set(sameComposition.map(function (item) { return String(item.id); }));
        const optionIds = new Set(sameOptions.map(function (item) { return String(item.id); }));
        const visibleUnverifiedCount = unverifiedMatches.filter(function (item) {
            return !sameIds.has(String(item.id)) && !optionIds.has(String(item.id));
        }).length;
        const liveListingCount = (livePriceData && !livePriceData.restricted && Array.isArray(livePriceData.matches) ? livePriceData.matches.length : 0) +
            (liveApiData && !liveApiData.restricted && Array.isArray(liveApiData.matches) ? liveApiData.matches.length : 0);
        function hasOtherListings() {
            return Boolean(sameComposition.length || sameOptions.length || referenceOptions.length ||
                visibleUnverifiedCount || liveListingCount);
        }
        const renderReferencePrices = function () {
            if (!referenceOptions.length) return '';
            return '<section class="comparison-section reference-price-section">' +
                '<h3>Jan Aushadhi list price for the same composition <span class="count-badge">' + referenceOptions.length + '</span></h3>' +
                '<p class="disclaimer">' + escapeHtml(referenceNote(referenceOptions[0])) + '</p>' +
                '<div class="substitutes-list">' + referenceOptions.map(function (item) {
                    const unit = item.unit || 'unit';
                    const unitLabel = item.price_per_unit
                        ? 'Rs. ' + formatUnitPrice(item.price_per_unit) + ' per ' + unit
                        : '';
                    const observed = formatDateValue(item.observed_at);
                    const dateLabel = observed
                        ? 'List dated ' + observed + (item.price_is_current ? '' : ' - over a year old')
                        : (item.edition ? 'Edition ' + item.edition + ', list date not published' : 'List date not published');
                    const difference = Number(item.difference_per_unit || 0);
                    const differenceLabel = !item.reference_price_per_unit || !difference
                        ? ''
                        : difference > 0
                            ? 'Rs. ' + formatUnitPrice(difference) + ' per ' + unit + ' below the recorded price of this product'
                            : 'Rs. ' + formatUnitPrice(-difference) + ' per ' + unit + ' above the recorded price of this product';
                    const percent = Number(item.savings_percent || 0);
                    return '<article class="comparison-item substitute">' +
                        '<div class="comparison-header"><div class="flex-grow">' +
                        '<h4>' + escapeHtml(item.product_name || 'Generic product') + '</h4>' +
                        '<p>' + escapeHtml(item.composition || 'Same recorded composition') + '</p></div>' +
                        '<div class="comparison-price"><span class="price-large">Rs. ' + formatPrice(item.price) + '</span>' +
                        (percent > 0 && item.price_is_current
                            ? '<span class="savings-badge ' + savingsClass(percent) + '">Save ' + percent.toFixed(0) + '%</span>'
                            : Number(item.estimated_savings_percent || 0) > 0
                                ? '<span class="savings-badge estimated">Est. save ' + Number(item.estimated_savings_percent).toFixed(0) + '%</span>'
                                : '<span class="comparison-source">List price</span>') +
                        '</div></div>' +
                        '<div class="comparison-details">' +
                        '<span class="badge">' + escapeHtml(item.pack || 'Pack unknown') + '</span>' +
                        (unitLabel ? '<span class="badge secondary">' + escapeHtml(unitLabel) + '</span>' : '') +
                        (differenceLabel ? '<span class="comparison-source">' + escapeHtml(differenceLabel) + '</span>' : '') +
                        '<span class="comparison-source">' + escapeHtml(item.source || 'Jan Aushadhi (PMBJP)') + ' · ' + escapeHtml(dateLabel) + '</span>' +
                        '</div></article>';
                }).join('') + '</div></section>';
        };
        const renderSameComposition = function () {
            if (!sameComposition.length) return '';
            return '<section class="comparison-section same-composition-section">' +
                '<h3>Cheaper same-composition options <span class="count-badge">' + sameComposition.length + '</span></h3>' +
                '<p class="disclaimer">Same ingredients and strength, recent prices, compared per tablet or unit. Ask your doctor or pharmacist before switching.</p>' +
                '<div class="substitutes-list">' + sameComposition.map(function (item, idx) {
                    const percent = Number(item.savings_percent || 0);
                    const unit = item.price_per_unit_value
                        ? 'Rs. ' + formatUnitPrice(item.price_per_unit_value) + ' per unit'
                        : '';
                    return '<article class="comparison-item substitute">' +
                        '<div class="comparison-header">' +
                        '<div class="rank-badge">#' + (idx + 1) + '</div>' +
                        '<div class="flex-grow"><h4>' + escapeHtml(item.medicine_name) + '</h4>' +
                        '<p>' + escapeHtml(item.brand_name || item.composition || 'Same recorded composition') + '</p></div>' +
                        '<div class="comparison-price"><span class="price-large">Rs. ' + formatPrice(item.price) + '</span>' +
                        (percent > 0 && item.savings_reliable
                            ? '<span class="savings-badge ' + savingsClass(percent) + '">Save ' + percent.toFixed(0) + '%</span>'
                            : '<span class="comparison-source">Lower catalog price</span>') +
                        '</div></div>' +
                        '<div class="comparison-details">' +
                        '<span class="badge">' + escapeHtml(item.dosage_form || 'Form') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.strength || 'Strength') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.pack_size || 'Pack unknown') + '</span>' +
                        (unit ? '<span class="badge secondary">' + escapeHtml(unit) + '</span>' : '') +
                        '<span class="comparison-source">' + priceProvenance(normalizeMedicine(item)) + '</span>' +
                        (item.savings_amount > 0 && item.savings_reliable
                            ? '<span class="savings-text">Save Rs. ' + formatPrice(item.savings_amount) + (item.savings_basis === 'per unit' ? ' per unit' : ' per pack') + '</span>'
                            : '') +
                        (item.savings_reliable ? '' : '<span class="comparison-source">Catalog price - confirm current price</span>') +
                        '</div>' +
                        '<div class="comparison-actions"><a href="/medicine/' + encodeURIComponent(item.id) + '" class="btn btn-outline btn-sm">View Details</a></div>' +
                        '</article>';
                }).join('') + '</div></section>';
        };
        const renderSameCompositionOptions = function () {
            if (!sameOptions.length) return '';
            const noClaimNote = data && !data.reference_price_available
                ? 'No price for this product, so no saving is claimed.'
                : data && data.reference_price_is_current
                    ? 'No cheaper current price found, so no saving is claimed.'
                        : sameOptions.some(function (item) { return Number(item.estimated_savings_percent || 0) > 0; })
                        ? 'Savings are estimates from old catalog prices; check at your pharmacy.'
                        : 'Prices are old catalog prices, so no saving is claimed.';
            return '<section class="comparison-section same-composition-section">' +
                '<h3>Same-composition catalog options <span class="count-badge">' + sameOptions.length + '</span></h3>' +
                '<p class="disclaimer">' + noClaimNote + ' Same ingredients, strength and form. Ask your doctor or pharmacist before switching.</p>' +
                (data && data.injectable_note ? '<p class="disclaimer injectable-note">' + escapeHtml(data.injectable_note) + '</p>' : '') +
                '<div class="substitutes-list">' + sameOptions.map(function (item, idx) {
                    const unit = item.price_per_unit_value
                        ? 'Rs. ' + formatUnitPrice(item.price_per_unit_value) + ' per unit'
                        : '';
                    return '<article class="comparison-item substitute">' +
                        '<div class="comparison-header">' +
                        '<div class="rank-badge">#' + (idx + 1) + '</div>' +
                        '<div class="flex-grow"><h4>' + escapeHtml(item.medicine_name) + '</h4>' +
                        '<p>' + escapeHtml(item.brand_name || item.composition || 'Same recorded composition') + '</p></div>' +
                        '<div class="comparison-price"><span class="price-large">Rs. ' + formatPrice(item.price) + '</span>' +
                        (Number(item.estimated_savings_percent || 0) > 0
                            ? '<span class="savings-badge estimated">Est. save ' + Number(item.estimated_savings_percent).toFixed(0) + '%</span>'
                            : item.listed_price_lower
                                ? '<span class="savings-badge estimated">Lower listed price</span>'
                                : '') +
                        '<span class="comparison-source">Catalog price (unverified)</span></div></div>' +
                        (listingLabel(item) ? '<p class="listing-label">' + escapeHtml(listingLabel(item)) + '</p>' : '') +
                        outlierNote(item) +
                        '<div class="comparison-details">' +
                        '<span class="badge">' + escapeHtml(item.dosage_form || 'Form') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.strength || 'Strength') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.pack_size || (item.price_basis ? 'Pack size not recorded' : 'Pack unknown')) + '</span>' +
                        (unit ? '<span class="badge secondary">' + escapeHtml(unit) + '</span>' : '') +
                        '<span class="comparison-source">' + priceProvenance(normalizeMedicine(item)) + '</span>' +
                        '</div>' +
                        '<div class="comparison-actions"><a href="/medicine/' + encodeURIComponent(item.id) + '" class="btn btn-outline btn-sm">View Details</a></div>' +
                        '</article>';
                }).join('') + '</div></section>';
        };
        const renderUnverifiedMatches = function (matches) {
            matches = matches.filter(function (item) {
                return !sameIds.has(String(item.id)) && !optionIds.has(String(item.id));
            });
            if (!matches.length) return '';
            return '<section class="comparison-section unverified-section">' +
                '<h3>Same-ingredient catalog matches <span class="count-badge">' + Number(data.potential_match_count || matches.length) + '</span></h3>' +
                '<p class="disclaimer">For reference only. Prices may be old. Ask your doctor or pharmacist before switching.</p>' +
                '<div class="substitutes-list">' + matches.map(function (item) {
                    const priceLabel = Number(item.price || 0) > 0
                        ? 'Rs. ' + formatPrice(item.price) + ' · ' + priceProvenance(normalizeMedicine(item))
                        : 'No catalog price';
                    return '<article class="comparison-item substitute unverified-match">' +
                        '<div class="comparison-header"><div class="flex-grow"><h4>' + escapeHtml(item.medicine_name) + '</h4>' +
                        '<p>' + escapeHtml(item.brand_name || item.composition || 'Same recorded ingredients') + '</p></div></div>' +
                        '<div class="comparison-details">' +
                        '<span class="badge">' + escapeHtml(item.dosage_form || 'Form unknown') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.strength || 'Strength unknown') + '</span>' +
                        '<span class="badge secondary">' + escapeHtml(item.release_type || 'Release not verified') + '</span>' +
                        '<span class="badge">' + escapeHtml(item.pack_size || 'Pack size unknown') + '</span>' +
                        '<span class="comparison-source">' + escapeHtml(priceLabel) + '</span>' +
                        '</div><p class="verification-gaps"><strong>Needs checking:</strong> ' + escapeHtml((item.verification_gaps || ['Product evidence unavailable']).join('; ')) + '</p>' +
                        '<div class="comparison-actions"><a href="/medicine/' + encodeURIComponent(item.id) + '" class="btn btn-outline btn-sm">View Details</a></div>' +
                        '</article>';
                }).join('') + '</div></section>';
        };

        if (!data || !data.success || !data.substitutes || data.substitutes.length === 0) {
            const title = data && data.comparison_status === "restricted_class"
                ? "Cheaper options are not shown"
                : data && data.comparison_status === "insufficient_product_data"
                ? "Product data is incomplete"
                : data && data.comparison_status === "cheaper_same_composition"
                    ? "Cheaper same-composition options"
                    : data && data.comparison_status === "reference_price_unknown"
                        ? "Lowest-priced same-composition options"
                        : data && data.comparison_status === "catalog_price_unverified"
                            ? "Same-composition catalog options"
                            : data && data.comparison_status === "reference_pack_unknown"
                                ? "Same-composition catalog options"
                                : hasOtherListings()
                                    ? "Same-ingredient options (savings not verified)"
                                    : "No verified alternatives found";
            const listedWithoutVerifiedSavings = title === "Same-ingredient options (savings not verified)";
            const explanation = listedWithoutVerifiedSavings
                ? "Same ingredients and strength. Savings not confirmed. Ask your doctor or pharmacist before switching."
                : data && data.message
                ? data.message
                : "No product-specific verified alternatives with recent comparable prices are available.";
            const sameHtml = renderSameComposition() + renderSameCompositionOptions() + renderReferencePrices();
            const emptyHtml = sameComposition.length || sameOptions.length || referenceOptions.length ? '' : '<div class="empty-state">' +
                '<span class="feature-icon"><span class="icon icon-package"></span></span>' +
                '<h3>' + escapeHtml(title) + '</h3>' +
                '<p>' + escapeHtml(explanation) + '</p>' +
                '</div>';
            body.innerHTML = emptyHtml + sameHtml + renderUnverifiedMatches(unverifiedMatches) + renderLivePriceMatches() + renderLiveApiMatches();
            return;
        }

        // Render comparison results
        const original = data.original_medicine;
        const substitutes = data.substitutes;
        const maxSavings = data.max_savings_percent || 0;


        body.innerHTML = '<div class="comparison-summary">' +
            '<div class="summary-card success">' +
            '<span class="icon icon-trending-down"></span>' +
            '<div><strong>Verified price difference up to ' + maxSavings.toFixed(0) + '%</strong><small>Same recorded pack size</small></div>' +
            '</div>' +
            '<div class="summary-card info">' +
            '<span class="icon icon-package"></span>' +
            '<div><strong>' + substitutes.length + ' evidence-verified alternatives' + '</strong><small>Same recorded ingredients, strength, form and pack</small></div>' +
            '</div>' +
            '</div>' +
            '<div class="comparison-section">' +
            '<h3>Original Medicine</h3>' +
            '<div class="comparison-item original">' +
            '<div class="comparison-header">' +
            '<div><h4>' + escapeHtml(original.medicine_name) + '</h4>' +
            '<p>' + escapeHtml(original.brand_name || original.composition || 'Standard composition') + '</p></div>' +
            '<div class="comparison-price"><span class="price-large">Rs. ' + formatPrice(original.price) + '</span></div>' +
            '</div>' +
            '<div class="comparison-details">' +
            '<span class="badge">' + escapeHtml(original.medicine_category || 'Medicine') + '</span>' +
            '<span class="badge secondary">' + escapeHtml(original.dosage_form || 'Standard form') + '</span>' +
            '<span class="badge">' + escapeHtml(original.strength || 'Standard strength') + '</span>' +
            '<span class="badge secondary">' + escapeHtml(original.release_type || 'Release not verified') + '</span>' +
            '<span class="badge">' + escapeHtml(original.pack_size || 'Pack size unknown') + '</span>' +
            '<span class="comparison-source">' + priceProvenance(normalizeMedicine(original)) + '</span>' +
            '</div>' +
            '</div>' +
            '</div>' +
            '<div class="comparison-section">' +
            '<h3>Evidence-verified alternatives <span class="count-badge">' + substitutes.length + '</span></h3>' +
            '<div class="substitutes-list">' +
            substitutes.map(function(sub, idx) {
                const savingsPercent = sub.savings_percent || 0;
                const savingsAmount = sub.savings_amount || 0;
                const savingsClass = savingsPercent > 50 ? 'high' : savingsPercent > 25 ? 'medium' : 'low';

                return '<div class="comparison-item substitute">' +
                    '<div class="comparison-header">' +
                    '<div class="rank-badge">#' + (idx + 1) + '</div>' +
                    '<div class="flex-grow">' +
                    '<h4>' + escapeHtml(sub.medicine_name) + '</h4>' +
                    '<p>' + escapeHtml(sub.brand_name || sub.composition || 'Same composition') + '</p>' +
                    '</div>' +
                    '<div class="comparison-price">' +
                    '<span class="price-large">Rs. ' + formatPrice(sub.price) + '</span>' +
                    (savingsPercent > 0 ? '<span class="savings-badge ' + savingsClass + '">Save ' + savingsPercent.toFixed(0) + '%</span>' : '') +
                    '</div>' +
                    '</div>' +
                    '<div class="comparison-details">' +
                    '<span class="badge">' + escapeHtml(sub.medicine_category || 'Medicine') + '</span>' +
                    '<span class="badge secondary">' + escapeHtml(sub.dosage_form || 'Form') + '</span>' +
                    '<span class="badge">' + escapeHtml(sub.strength || 'Strength') + '</span>' +
                    '<span class="badge secondary">' + escapeHtml(sub.release_type || 'Release not verified') + '</span>' +
                    '<span class="badge">' + escapeHtml(sub.pack_size || 'Pack size unknown') + '</span>' +
                    (sub.match_classification ? '<span class="badge secondary">' + escapeHtml(sub.match_classification) + '</span>' : '') +
                    '<span class="comparison-source">' + priceProvenance(normalizeMedicine(sub)) + '</span>' +
                    (sub.equivalence_evidence && sub.equivalence_evidence.source_url ? '<a class="comparison-source" href="' + escapeHtml(sub.equivalence_evidence.source_url) + '" target="_blank" rel="noopener noreferrer">View equivalence evidence</a>' : '') +
                    (savingsAmount > 0 ? '<span class="savings-text">You save Rs. ' + formatPrice(savingsAmount) + '</span>' : '') +
                    '</div>' +
                    '<div class="comparison-actions">' +
                    '<a href="/medicine/' + sub.id + '" class="btn btn-outline btn-sm">View Details</a>' +
                    '</div>' +
                    '</div>';
            }).join('') +
            '</div>' +
            '</div>' +
            '<div class="comparison-footer">' +
            '<p class="disclaimer"><span class="icon icon-alert-circle"></span> Ask your doctor or pharmacist before changing medicines.</p>' +
            '</div>' + renderSameComposition() + renderSameCompositionOptions() + renderReferencePrices() + renderUnverifiedMatches(unverifiedMatches) + renderLivePriceMatches() + renderLiveApiMatches();
    };

    window.closeComparison = function() {
        const modal = document.getElementById("comparisonModal");
        if (modal) {
            modal.classList.remove("active");
            document.body.style.overflow = "";
        }
        if (modalReturnFocus && document.contains(modalReturnFocus)) {
            modalReturnFocus.focus();
        }
        modalReturnFocus = null;
    };

    // Close modal on Escape key
    document.addEventListener("keydown", function(event) {
        if (event.key === "Escape") {
            closeComparison();
        }
    });
})();
