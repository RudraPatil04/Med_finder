# Components (no framework; CSS classes in static/css/style.css, markup in templates + static/js/app.js)

Reusable CSS classes: .btn .btn-gradient .btn-outline .glass .panel .pill-label .eyebrow .feature-icon .service-card .category-card .hero-search .search-toolbar .chip-group .faq-list

## Medicine card, row, detail (static/js/app.js)
```js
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
            '<div class="detail-price-panel"><div class="price' + (m.price ? '' : ' price-missing') + '">' + priceLabel(m) + '</div><div class="mrp">' + priceProvenance(m) + '</div></div>' +
            buyActions(item.buy_links, m) +
            '<section class="cheaper-panel detail-cheaper" id="cheaperAlternatives" hidden></section>' +
            '</section>' +
            '<section><article class="panel surface-only detail-copy">' +
            '<div class="badge-row"><span class="badge">' + escapeHtml(m.category || "Medicine") + '</span><span class="badge secondary">' + escapeHtml(m.form || "Form") + '</span>' +
            (m.apiSource ? '<span class="badge secondary">Live catalog record</span>' : '') + '</div>' +
            '<h1>' + escapeHtml(m.name) + '</h1><p class="subline">' + escapeHtml(m.brand || "Brand") + (m.manufacturer ? ' | by ' + escapeHtml(m.manufacturer) : '') + '</p>' +
            (m.apiSource ? '<p class="subline">Added from the ' + escapeHtml(m.apiSource) + '.' + (Number(m.price) > 0 ? ' The price shown is the live listing price from that catalog.' : ' No price is recorded for this product.') + '</p>' : '') +
            '<dl class="field-grid"><div><dt>Strength</dt><dd>' + escapeHtml(m.strength || "-") + '</dd></div><div><dt>Form</dt><dd>' + escapeHtml(m.form || "-") + '</dd></div><div><dt>Composition</dt><dd>' + escapeHtml(m.composition || "-") + '</dd></div></dl>' +
            '</article>' +
            '<article class="ai-panel" id="detailSummary" aria-live="polite"><h2><span class="icon icon-shuffle"></span> Price summary</h2>' +
            '<p data-summary-text>Checking same-composition options and prices…</p></article>' +
            '<div class="detail-info-grid">' +
            usesCard(item.ingredient_uses, item.ingredient_uses_note) +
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
```

## Cheaper option rows (static/js/app.js)
```js
    function renderCheaperItems(items, priceKnown, mode) {
        const badges = alternativeBadges(items, priceKnown);
        return sortAlternatives(items, mode).map(function (item) {
            const unitLabel = item.price_per_unit_value
                ? 'Rs. ' + formatUnitPrice(item.price_per_unit_value) + ' per unit'
                : (item.savings_basis === 'per pack' ? 'Same pack size' : '');
            const labels = badges[String(item.id)] || [];
            const verified = priceKnown && item.savings_reliable;
            const pill = verified
                ? '<small class="savings-badge ' + savingsClass(item.savings_percent) + '">Save ' + Number(item.savings_percent).toFixed(0) + '%</small>'
                : Number(item.estimated_savings_percent || 0) > 0
                    ? '<small class="savings-badge estimated">Est. save ' + Number(item.estimated_savings_percent).toFixed(0) + '%</small>'
                    : '';
            const checked = verified ? formatDateValue(item.price_checked_at) : '';
            const source = verified ? (checked ? 'Checked ' + checked : 'Recently checked price') : 'Catalog price (unverified)';
            return '<a class="cheaper-item" href="/medicine/' + encodeURIComponent(item.id) + '">' +
                '<div class="cheaper-copy"><strong>' + escapeHtml(item.medicine_name) + '</strong>' +
                '<small>' + escapeHtml(item.brand_name || item.manufacturer || 'Same composition') +
                ' · ' + escapeHtml(item.pack_size || 'Pack unknown') + '</small>' +
                '</div>' +
                cheaperPriceBlock(item.price, pill, source, unitLabel) +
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

```
