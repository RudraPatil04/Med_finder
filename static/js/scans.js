/* Scans and reports page: scan tabs and the report explainer. */
(function () {
    "use strict";

    var SAMPLE = "MRI LUMBOSACRAL SPINE\n" +
        "Findings: Normal lumbar lordosis. Vertebral bodies show normal height and marrow signal.\n" +
        "L4-L5: Diffuse disc bulge indenting the thecal sac with mild bilateral neural foraminal narrowing.\n" +
        "L5-S1: Posterocentral disc protrusion abutting the left S1 nerve root. No evidence of spinal stenosis.\n" +
        "Degenerative changes with small anterior osteophytes.\n" +
        "Impression: L4-L5 disc bulge and L5-S1 disc protrusion as described. Clinical correlation recommended.";

    function esc(value) {
        return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
            return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
        });
    }

    function safeUrl(url) {
        return /^(https:\/\/medlineplus\.gov\/|\/disease\?q=)/.test(url || "") ? url : "#";
    }

    /* ---- tabs ---- */
    var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-scan-tab]"));
    function select(id, focus) {
        tabs.forEach(function (tab) {
            var on = tab.getAttribute("data-scan-tab") === id;
            tab.setAttribute("aria-selected", on ? "true" : "false");
            tab.tabIndex = on ? 0 : -1;
            if (on && focus) tab.focus();
        });
        document.querySelectorAll("[data-scan-panel]").forEach(function (panel) {
            panel.hidden = panel.getAttribute("data-scan-panel") !== id;
        });
        try { history.replaceState(null, "", "?scan=" + encodeURIComponent(id)); } catch (e) { /* ignore */ }
    }
    tabs.forEach(function (tab, index) {
        tab.tabIndex = tab.getAttribute("aria-selected") === "true" ? 0 : -1;
        tab.addEventListener("click", function () { select(tab.getAttribute("data-scan-tab")); });
        tab.addEventListener("keydown", function (event) {
            var step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
            if (!step) return;
            event.preventDefault();
            var next = tabs[(index + step + tabs.length) % tabs.length];
            select(next.getAttribute("data-scan-tab"), true);
        });
    });

    /* ---- report explainer ---- */
    var form = document.getElementById("reportForm");
    if (!form) return;
    var textArea = document.getElementById("reportText");
    var fileInput = document.getElementById("reportFile");
    var fileLabel = document.getElementById("reportFileLabel");
    var submit = document.getElementById("reportSubmit");
    var result = document.getElementById("reportResult");
    var status = document.getElementById("reportStatus");

    var preview = document.getElementById("reportPreview");
    var drop = document.getElementById("reportDrop");
    var clearBtn = document.getElementById("reportClear");
    var DEFAULT_LABEL = fileLabel.textContent;
    var previewUrl = null;

    function showFile() {
        var file = fileInput.files && fileInput.files[0];
        fileLabel.textContent = file ? file.name : DEFAULT_LABEL;
        if (previewUrl) { URL.revokeObjectURL(previewUrl); previewUrl = null; }
        if (file && /^image\//.test(file.type)) {
            previewUrl = URL.createObjectURL(file);
            preview.src = previewUrl;
            preview.hidden = false;
        } else {
            preview.hidden = true;
            preview.removeAttribute("src");
        }
        drop.classList.toggle("has-file", !!file);
        clearBtn.hidden = !file;
    }

    function clearFile() {
        fileInput.value = "";
        showFile();
    }

    document.getElementById("reportSample").addEventListener("click", function () {
        textArea.value = SAMPLE;
        clearFile();
        textArea.focus();
    });
    clearBtn.addEventListener("click", clearFile);
    fileInput.addEventListener("change", showFile);
    ["dragenter", "dragover"].forEach(function (name) {
        drop.addEventListener(name, function () { drop.classList.add("drag"); });
    });
    ["dragleave", "drop"].forEach(function (name) {
        drop.addEventListener(name, function () { drop.classList.remove("drag"); });
    });

    function announce(message) { status.textContent = message; }

    function urgentBlock(data) {
        if (!data.urgent || !data.urgent.length) return "";
        return '<div class="report-urgent" role="alert"><span class="icon icon-alert-circle" aria-hidden="true"></span><div>' +
            "<strong>Contact your doctor today.</strong> The report mentions " +
            data.urgent.map(function (p) { return "“" + esc(p) + "”"; }).join(", ") +
            ", which can need prompt care. If you have severe symptoms now, call 112." +
            '<a class="pf-btn small marigold" href="https://www.google.com/maps/search/hospital+near+me" target="_blank" rel="noopener">Find a hospital</a></div></div>';
    }

    function aiBlock(ai) {
        if (!ai) return "";
        var html = '<article class="report-card ai"><p class="report-tag">' + esc(ai.label) + "</p>";
        if (ai.scan_type) html += "<h3>" + esc(ai.scan_type) + "</h3>";
        html += '<p class="report-summary">' + esc(ai.summary) + "</p>";
        if (ai.terms && ai.terms.length) {
            html += "<h4>Words from your report</h4><dl class=\"term-list\">" + ai.terms.map(function (t) {
                return "<div><dt>" + esc(t.term) + "</dt><dd>" + esc(t.meaning) + "</dd></div>";
            }).join("") + "</dl>";
        }
        if (ai.questions && ai.questions.length) {
            html += "<h4>Questions you could ask your doctor</h4><ul>" + ai.questions.map(function (q) {
                return "<li>" + esc(q) + "</li>";
            }).join("") + "</ul>";
        }
        return html + "</article>";
    }

    function termsBlock(terms) {
        if (!terms || !terms.length) {
            return '<article class="report-card"><h3>Common report words</h3><p class="muted-copy">None of the common report words in our list were found. Ask your doctor to go through the report with you.</p></article>';
        }
        return '<article class="report-card"><h3>Common report words found</h3>' +
            '<p class="report-tag plain">General meanings from Med Finder’s word list. They explain the word, not your result.</p>' +
            '<dl class="term-list">' + terms.map(function (t) {
                var flags = "";
                if (t.not_seen) flags += '<span class="term-flag ok">Report may say this was not seen</span>';
                if (t.prompt && !t.not_seen) flags += '<span class="term-flag warn">Ask your doctor soon</span>';
                return "<div><dt>" + esc(t.term) + (t.matched && t.matched.length && t.matched[0] !== t.term ?
                    ' <small>(' + esc(t.matched.join(", ")) + ")</small>" : "") + flags + "</dt><dd>" + esc(t.meaning) + "</dd></div>";
            }).join("") + "</dl></article>";
    }

    function topicsBlock(topics) {
        if (!topics || !topics.length) return "";
        return '<article class="report-card"><h3>Conditions named in the report</h3>' +
            '<p class="report-tag plain">A name in a report does not mean you have it: reports also list what was checked and not found. From MedlinePlus, U.S. National Library of Medicine.</p>' +
            '<ul class="topic-list">' + topics.map(function (t) {
                return "<li><div><strong>" + esc(t.name) + "</strong>" +
                    (t.not_seen ? ' <span class="term-flag ok">Report may say this was not seen</span>' : "") +
                    "<p>" + esc(t.summary) + "</p></div>" +
                    '<a class="pf-btn outline small" href="' + esc(safeUrl(t.disease_url)) + '">Read more</a></li>';
            }).join("") + "</ul></article>";
    }

    function list(items) {
        return "<ul>" + (items || []).map(function (i) { return "<li>" + esc(i) + "</li>"; }).join("") + "</ul>";
    }

    function conditionCard(c, open) {
        if (!c) return "";
        var url = /^https:\/\/medlineplus\.gov\//.test(c.url || "") ? c.url : "#";
        return '<article class="cond-card">' +
            '<header class="cond-head"><span class="cond-icon"><span class="icon ' + esc(c.icon) + '" aria-hidden="true"></span></span>' +
            "<div><h4>" + esc(c.name) + "</h4><p>" + esc(c.summary) + "</p></div></header>" +
            '<p class="cond-onscan"><span class="cond-label">On the scan</span>' + esc(c.on_scan) + "</p>" +
            '<details class="cond-more"' + (open ? " open" : "") + "><summary>Symptoms, treatment and precautions</summary>" +
            '<div class="cond-grid">' +
            '<section class="cond-block"><h5>Common symptoms</h5>' + list(c.symptoms) + "</section>" +
            '<section class="cond-block treat"><h5>How doctors treat it</h5>' + list(c.treatment) + "</section>" +
            '<section class="cond-block care"><h5>Precautions and what to do</h5>' + list(c.precautions) + "</section>" +
            '<section class="cond-block urgent"><h5>Get urgent care (112) if</h5>' + list(c.urgent) + "</section>" +
            "</div></details>" +
            '<p class="cond-source">Source: <a href="' + esc(url) + '" target="_blank" rel="noopener">MedlinePlus: ' + esc(c.topic) + "</a>. " +
            '<a href="' + esc(safeUrl(c.disease_url)) + '">Full guide</a></p></article>';
    }

    function imageBlock(data) {
        var r = data.image_check;
        var levels = { low: 1, medium: 2, high: 3 };
        var bars = "";
        for (var i = 1; i <= 3; i++) bars += '<span class="' + (i <= (levels[r.confidence] || 1) ? "on" : "") + '"></span>';
        var html = '<article class="report-card image-check tone-' + esc(r.tone) + '">' +
            '<p class="report-tag">' + esc(data.image_label) + "</p>" +
            '<div class="ic-top">' +
            (preview.src && !preview.hidden ? '<img class="ic-thumb" src="' + esc(preview.src) + '" alt="Your uploaded scan">' : "") +
            '<div><p class="ic-kind">' + esc(r.modality_name) + (r.body_part ? " \u00b7 " + esc(r.body_part) : "") + "</p>" +
            '<h3 class="ic-headline">' + esc(r.headline) + "</h3>" +
            '<p class="ic-advice">' + esc(r.advice) + "</p>" +
            '<div class="ic-meta"><span class="ic-conf" title="How sure the AI says it is">AI confidence: <b>' + esc(r.confidence) +
            '</b><span class="ic-bars" aria-hidden="true">' + bars + "</span></span>" +
            '<span class="ic-quality">Image quality: <b>' + esc(r.image_quality) + "</b></span></div></div></div>" +
            "<h4>What the AI describes</h4>" + list(r.observations) +
            (r.why_unsure ? '<p class="ic-why"><span class="icon icon-info" aria-hidden="true"></span>' + esc(r.why_unsure) + "</p>" : "") +
            "</article>";
        if (r.condition) {
            html += '<h3 class="report-sub">What to do next</h3>' + conditionCard(r.condition, true);
        }
        return html;
    }

    function render(data) {
        if (data.kind === "scan_image" && data.image_check) {
            result.innerHTML = imageBlock(data) +
                '<p class="report-disclaimer" role="note"><span class="icon icon-shield" aria-hidden="true"></span>' +
                "<span><strong>Not a diagnosis.</strong> " + esc(data.disclaimer) + " " + esc(data.urgent_note) + "</span></p>";
            result.hidden = false;
            return;
        }
        var html = urgentBlock(data);
        if (data.offline_message) {
            html += '<p class="report-offline"><span class="icon icon-info" aria-hidden="true"></span>' + esc(data.offline_message) + "</p>";
        }
        html += aiBlock(data.ai);
        var topics = topicsBlock(data.topics);
        html += '<div class="report-columns' + (topics ? "" : " single") + '">' + termsBlock(data.terms) + topics + "</div>";
        if (data.conditions && data.conditions.length) {
            html += '<h3 class="report-sub">About the conditions in your report</h3><div class="cond-cards">' +
                data.conditions.map(function (c) { return conditionCard(c, false); }).join("") + "</div>";
        }
        if (data.read_by && data.read_by !== "pasted text" && data.report_text) {
            html += '<details class="report-card"><summary>Text read from your file (' + esc(data.read_by) +
                ')</summary><pre class="ocr-text">' + esc(data.report_text) + "</pre></details>";
        }
        html += '<p class="report-disclaimer" role="note"><span class="icon icon-shield" aria-hidden="true"></span>' +
            "<span><strong>Not a diagnosis.</strong> " + esc(data.disclaimer) + "</span></p>";
        result.innerHTML = html;
        result.hidden = false;
    }

    form.addEventListener("submit", function (event) {
        event.preventDefault();
        var file = fileInput.files && fileInput.files[0];
        var text = textArea.value.trim();
        if (!file && text.length < 10) {
            result.hidden = false;
            result.innerHTML = '<p class="report-offline">Paste the text of your report, or upload a photo or PDF of it.</p>';
            announce("Paste the report text or upload a file.");
            textArea.focus();
            return;
        }
        var body = new FormData();
        body.append("text", text);
        if (file) body.append("file", file);
        submit.disabled = true;
        submit.lastChild.textContent = file ? "Checking\u2026 (can take 20 seconds)" : "Explaining\u2026";
        announce("Explaining your report.");
        fetch("/api/scan-report", { method: "POST", body: body })
            .then(function (response) { return response.json(); })
            .then(function (data) {
                if (!data.success) {
                    result.hidden = false;
                    result.innerHTML = '<p class="report-offline">' + esc(data.message || "The report could not be read.") + "</p>";
                    announce(data.message || "The report could not be read.");
                    return;
                }
                render(data);
                announce(data.kind === "scan_image" ? "Image check ready." : "Explanation ready. " + (data.terms ? data.terms.length : 0) + " report words explained.");
                result.scrollIntoView({ behavior: "smooth", block: "start" });
            })
            .catch(function () {
                result.hidden = false;
                result.innerHTML = '<p class="report-offline">The explainer could not be reached. Check that Med Finder is running and try again.</p>';
                announce("The explainer could not be reached.");
            })
            .then(function () {
                submit.disabled = false;
                submit.lastChild.textContent = "Check and explain";
            });
    });
})();
