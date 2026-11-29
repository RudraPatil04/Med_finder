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

    document.getElementById("reportSample").addEventListener("click", function () {
        textArea.value = SAMPLE;
        fileInput.value = "";
        fileLabel.textContent = "Upload photo or PDF";
        textArea.focus();
    });

    fileInput.addEventListener("change", function () {
        var file = fileInput.files && fileInput.files[0];
        fileLabel.textContent = file ? file.name : "Upload photo or PDF";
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

    function render(data) {
        var html = urgentBlock(data);
        if (data.offline_message) {
            html += '<p class="report-offline"><span class="icon icon-info" aria-hidden="true"></span>' + esc(data.offline_message) + "</p>";
        }
        html += aiBlock(data.ai);
        var topics = topicsBlock(data.topics);
        html += '<div class="report-columns' + (topics ? "" : " single") + '">' + termsBlock(data.terms) + topics + "</div>";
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
        submit.lastChild.textContent = "Explaining…";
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
                announce("Explanation ready. " + (data.terms ? data.terms.length : 0) + " report words explained.");
                result.scrollIntoView({ behavior: "smooth", block: "start" });
            })
            .catch(function () {
                result.hidden = false;
                result.innerHTML = '<p class="report-offline">The explainer could not be reached. Check that Med Finder is running and try again.</p>';
                announce("The explainer could not be reached.");
            })
            .then(function () {
                submit.disabled = false;
                submit.lastChild.textContent = "Explain in simple words";
            });
    });
})();
