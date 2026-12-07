/* Scan page: X-ray and MRI upload boxes, plus a paste-a-report explainer. */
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
        return /^(https:\/\/medlineplus\.gov\/|\/disease\?q=|\/search\?q=|\/scanner$)/.test(url || "") ? url : "#";
    }

    // Same limit as report_explainer.MAX_UPLOAD_BYTES on the server.
    var MAX_UPLOAD_BYTES = 10 * 1024 * 1024;

    var result = document.getElementById("reportResult");
    var status = document.getElementById("reportStatus");
    if (!result) return;
    var currentPreview = "";

    function announce(message) { status.textContent = message; }

    function urgentBlock(data) {
        if (!data.urgent || !data.urgent.length) return "";
        return '<div class="report-urgent" role="alert"><span class="icon icon-alert-circle" aria-hidden="true"></span><div>' +
            "<strong>Contact your doctor today.</strong> The report mentions " +
            data.urgent.map(function (p) { return "“" + esc(p) + "”"; }).join(", ") +
            ", which can need prompt care. If you have severe symptoms now, call 112." +
            '<a class="pf-btn small marigold" href="https://www.google.com/maps/search/hospital+near+me" target="_blank" rel="noopener">Find a hospital</a></div></div>';
    }

    function inShortBlock(ai) {
        if (!ai) return "";
        return '<article class="report-card ai report-inshort"><p class="report-tag">' + esc(ai.label) + "</p>" +
            '<h3>In short' + (ai.scan_type ? ': <span class="report-scan-type">' + esc(ai.scan_type) + "</span>" : "") + "</h3>" +
            '<p class="report-summary">' + esc(ai.summary) + "</p></article>";
    }

    function impressionBlock(lines) {
        if (!lines || !lines.length) return "";
        return '<article class="report-card report-impression"><h3>What the report concludes</h3>' +
            '<p class="report-tag plain">Copied word for word from the “Impression” or “Conclusion” of your report. ' +
            "This is the part to go through first with your doctor.</p>" +
            "<ul>" + lines.map(function (l) { return "<li>" + esc(l) + "</li>"; }).join("") + "</ul></article>";
    }

    function measurementsBlock(rows) {
        if (!rows || !rows.length) return "";
        return '<article class="report-card report-measures"><h3>Measurements with a normal range</h3>' +
            '<p class="report-tag plain">Each value is compared only with the normal range printed next to it on your report. ' +
            "A value outside the range is something to ask your doctor about, not a diagnosis.</p>" +
            '<ul class="measure-list">' + rows.map(function (m) {
                return '<li class="measure ' + esc(m.tone) + '"><span class="measure-name">' + esc(m.name) + "</span>" +
                    '<span class="measure-value"><strong>' + esc(m.value) + "</strong><small>Normal: " + esc(m.range) + "</small></span>" +
                    '<span class="measure-status">' + esc(m.status) + "</span></li>";
            }).join("") + "</ul></article>";
    }

    function aiBlock(ai) {
        if (!ai || (!(ai.terms && ai.terms.length) && !(ai.questions && ai.questions.length))) return "";
        var html = '<article class="report-card ai"><p class="report-tag">' + esc(ai.label) + "</p>";
        if (ai.terms && ai.terms.length) {
            html += "<h3>Words from your report</h3><dl class=\"term-list\">" + ai.terms.map(function (t) {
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
        var html = (r.mismatch ? '<p class="report-offline ic-mismatch"><span class="icon icon-info" aria-hidden="true"></span>' + esc(r.mismatch) + "</p>" : "") +
            '<article class="report-card image-check tone-' + esc(r.tone) + '">' +
            '<p class="report-tag">' + esc(data.image_label) + "</p>" +
            '<div class="ic-top">' +
            (currentPreview ? '<img class="ic-thumb" src="' + esc(currentPreview) + '" alt="Your uploaded scan">' : "") +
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
            html += '<h3 class="report-sub">About this finding: what to do next</h3>' + conditionCard(r.condition, true);
        } else if (r.finding === "none_obvious") {
            html += '<p class="report-offline"><span class="icon icon-info" aria-hidden="true"></span>' +
                "No condition card is shown because the AI did not point to one. Your doctor or radiologist reads the original images and can tell you what they show.</p>";
        }
        return html;
    }

    function lungBlock(m) {
        if (!m) return "";
        var rows = (m.classes || []).map(function (c) {
            var pct = Math.max(0, Math.min(100, Number(c.percent) || 0));
            return '<li' + (c.flagged ? ' class="lm-flagged"' : "") + '><span class="lm-name">' + esc(c.name) +
                (c.flagged ? ' <span class="term-flag warn">Flagged</span>' : "") + "</span>" +
                '<span class="lm-bar" aria-hidden="true"><span style="width:' + pct + '%"></span>' +
                (c.alert_percent != null ? '<i class="lm-alert" style="left:' + Math.max(0, Math.min(100, Number(c.alert_percent) || 0)) + '%"></i>' : "") +
                "</span>" +
                '<span class="lm-pct">' + pct + "%</span>" +
                (c.alert_percent != null ? '<small class="lm-level">' + (c.flagged ? "Above" : "Below") +
                    " its alert level of " + esc(c.alert_percent) + "%" + (c.flagged ? "" : ", so not flagged") + "</small>" : "") +
                (c.note ? '<small class="lm-recall">' + esc(c.note) + "</small>" :
                    c.test_recall != null ? '<small class="lm-recall">finds ' + esc(Math.round(c.test_recall * 100)) + "% of these in testing</small>" : "") +
                "</li>";
        }).join("");
        return '<article class="report-card lung-model">' +
            '<p class="report-tag">' + esc(m.label) + "</p>" +
            '<h3 class="ic-headline">' + esc(m.headline) + "</h3>" +
            '<p class="ic-advice">' + esc(m.advice) + "</p>" +
            '<h4>' + (m.version === 3 ? "Chance for each disease" : "How closely it matches each class") + '</h4><ul class="lm-list">' + rows + "</ul>" +
            (m.external_note ? '<p class="ic-why"><span class="icon icon-info" aria-hidden="true"></span>' + esc(m.external_note) + "</p>" : "") +
            "</article>" +
            (m.condition ? '<h3 class="report-sub">About this match: what to do next</h3>' + conditionCard(m.condition, true) : "");
    }

    function prescriptionBlock(data) {
        var p = data.prescription || {};
        var html = '<div class="rx-result"><h3 class="report-sub">Your prescription in plain words</h3>' +
            '<p class="rx-label"><span class="icon icon-info" aria-hidden="true"></span>' + esc(data.image_label) + "</p>" +
            (p.summary && p.summary.length ? '<div class="rx-summary">' + p.summary.map(function (line, i) {
                return "<p" + (i ? ' class="rx-summary-note"' : "") + ">" + esc(line) + "</p>";
            }).join("") + "</div>" : "");
        if (p.vitals && p.vitals.length) {
            html += '<h4>Measurements on the page</h4><ul class="rx-vitals">' + p.vitals.map(function (v) {
                return '<li class="rx-vital' + (v.tone ? " " + esc(v.tone) : "") + '"><span>' + esc(v.name) + "</span><strong>" +
                    esc(v.value) + "</strong>" + (v.status ? "<small>" + esc(v.status) + "</small>" : "") + "</li>";
            }).join("") + '</ul><p class="rx-small">' + esc(p.vitals_note) + "</p>";
        }
        if (p.reasons && p.reasons.length) {
            html += '<h4>Reasons written next to the medicines</h4><ul class="rx-reasons">' +
                p.reasons.map(function (r) { return "<li>" + esc(r) + "</li>"; }).join("") + "</ul>";
        }
        html += '<h4>Medicines</h4><p class="rx-small">Tap a medicine to see products with the same ingredients and their prices. ' +
            "Ask your doctor or pharmacist before switching brands.</p><ol class=\"rx-meds\">" + (p.medicines || []).map(function (m) {
            var duration = m.duration_plain || m.duration;
            var when = [m.dose_plain || m.dose, m.timing_plain || m.timing, m.how_often_plain || m.how_often,
                duration ? (/^\d|^half/.test(duration) ? "for " : "") + duration : ""].filter(Boolean);
            var written = [m.dose_plain ? m.dose : "", m.timing_plain ? m.timing : "", m.how_often_plain ? m.how_often : "",
                m.duration_plain && m.duration_plain !== m.duration ? m.duration : ""].filter(Boolean);
            var check = m.check || [];
            return '<li class="rx-med' + (check.length ? " rx-check" : "") + '"><a class="rx-name" href="' + safeUrl(m.search_url) + '">' + esc(m.name) +
                ' <span class="icon icon-search" aria-hidden="true"></span></a>' +
                (check.length ? '<p class="rx-check-note"><span class="icon icon-alert-circle" aria-hidden="true"></span>' +
                    "<span><strong>Check on the paper:</strong> the " + esc(check.length > 1 ? check.slice(0, -1).join(", ") + " and " + check[check.length - 1] : check[0]) +
                    " may be misread from the handwriting.</span></p>" : "") +
                (m.composition ? '<p class="rx-comp">' + esc(m.composition) + "</p>" : "") +
                (when.length ? '<p class="rx-when"><strong>How to take:</strong> ' + esc(when.join(", ")) +
                    (written.length ? ' <span class="rx-small">(written “' + esc(written.join(", ")) + "”)</span>" : "") + "</p>" : "") +
                (m.written_reason ? '<p class="rx-why"><strong>Written reason:</strong> ' + esc(m.written_reason) + "</p>" : "") +
                (m.use ? '<p class="rx-use"><strong>Generally used for:</strong> ' + esc(m.use) +
                    (m.use_source === "ai" ? ' <span class="rx-small">(AI summary)</span>' : "") + "</p>" : "") + "</li>";
        }).join("") + "</ol>";
        if (p.advice && p.advice.length) {
            html += '<h4>Doctor’s advice and tests</h4><dl class="term-list">' + p.advice.map(function (a) {
                return "<dt>" + esc(a.item) + "</dt><dd>" + esc(a.meaning || "Ask your doctor what this is for.") + "</dd>";
            }).join("") + "</dl>";
        }
        if (p.notes && p.notes.length) { html += "<h4>Other notes on the page</h4>" + list(p.notes); }
        return html + '<p class="report-disclaimer" role="note"><span class="icon icon-shield" aria-hidden="true"></span>' +
            "<span><strong>Not medical advice.</strong> " + esc(p.note) + "</span></p></div>";
    }

    function render(data) {
        if (data.kind === "prescription" && data.prescription) {
            result.innerHTML = prescriptionBlock(data);
            result.hidden = false;
            return;
        }
        if (data.kind === "scan_image" && data.image_check) {
            result.innerHTML = imageBlock(data) + lungBlock(data.lung_model) +
                '<p class="report-disclaimer" role="note"><span class="icon icon-shield" aria-hidden="true"></span>' +
                "<span><strong>Not a diagnosis.</strong> " + esc(data.disclaimer) + " " + esc(data.urgent_note) + "</span></p>";
            result.hidden = false;
            return;
        }
        var html = urgentBlock(data);
        if (data.offline_message) {
            html += '<p class="report-offline"><span class="icon icon-info" aria-hidden="true"></span>' + esc(data.offline_message) + "</p>";
        }
        html += inShortBlock(data.ai) + impressionBlock(data.impression) + measurementsBlock(data.measurements) + aiBlock(data.ai);
        var topics = topicsBlock(data.topics);
        var words = termsBlock(data.terms);
        if (data.ai && data.terms && data.terms.length) {
            // The AI already explained the report's words: keep the fixed word list one tap away.
            words = '<details class="report-card report-more"><summary>More report words from Med Finder’s list (' +
                data.terms.length + ")</summary>" + words.replace(/^<article class="report-card">/, "<div>").replace(/<\/article>$/, "</div>") + "</details>";
        }
        html += '<div class="report-columns' + (topics ? "" : " single") + '">' + words + topics + "</div>";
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

    function showMessage(message, photo) {
        result.hidden = false;
        // Keep the uploaded photo in view next to the message, so an upload never looks lost.
        result.innerHTML = (photo ? '<div class="report-offline ic-failed"><img class="ic-thumb" src="' + esc(photo) +
            '" alt="Your uploaded photo"><p>' + esc(message) + "</p></div>" :
            '<p class="report-offline">' + esc(message) + "</p>");
        announce(message);
    }

    function send(body, button, busyText, idleText) {
        button.disabled = true;
        button.lastChild.textContent = busyText;
        announce(busyText);
        return fetch("/api/scan-report", { method: "POST", body: body })
            .then(function (response) {
                if (response.status === 413) {
                    return { success: false, message: "This file is larger than 10 MB. Please upload a smaller photo or PDF, or paste the report text." };
                }
                return response.json();
            })
            .then(function (data) {
                if (!data.success) {
                    showMessage(data.message || "The file could not be read.", currentPreview);
                    if (currentPreview) result.scrollIntoView({ behavior: "smooth", block: "start" });
                    if (data.scanner_url) {
                        result.innerHTML += '<p><a class="pf-btn outline small" href="' + safeUrl(data.scanner_url) + '">Open the prescription scanner</a></p>';
                    }
                    return;
                }
                render(data);
                announce(data.kind === "scan_image" ? "Scan check ready." : data.kind === "prescription" ? "Prescription explained." : "Explanation ready.");
                result.scrollIntoView({ behavior: "smooth", block: "start" });
            })
            .catch(function () { showMessage("The checker could not be reached. Check that Med Finder is running and try again."); })
            .then(function () {
                button.disabled = false;
                button.lastChild.textContent = idleText;
            });
    }

    /* ---- one upload box per scan type ---- */
    document.querySelectorAll("form[data-scan-type]").forEach(function (box) {
        var type = box.getAttribute("data-scan-type");
        var input = box.querySelector("[data-file]");
        var label = box.querySelector("[data-file-label]");
        var preview = box.querySelector("[data-preview]");
        var drop = box.querySelector("[data-drop]");
        var clear = box.querySelector("[data-clear]");
        var button = box.querySelector("[data-submit]");
        var defaultLabel = label.textContent;
        var idleText = button.lastChild.textContent;
        var url = null;

        function show() {
            var file = input.files && input.files[0];
            label.textContent = file ? file.name : defaultLabel;
            if (url) { URL.revokeObjectURL(url); url = null; }
            if (file && /^image\//.test(file.type)) {
                url = URL.createObjectURL(file);
                preview.src = url;
                preview.hidden = false;
            } else {
                preview.hidden = true;
                preview.removeAttribute("src");
            }
            drop.classList.toggle("has-file", !!file);
            clear.hidden = !file;
        }
        input.addEventListener("change", show);
        clear.addEventListener("click", function () { input.value = ""; show(); });
        ["dragenter", "dragover"].forEach(function (n) { drop.addEventListener(n, function () { drop.classList.add("drag"); }); });
        ["dragleave", "drop"].forEach(function (n) { drop.addEventListener(n, function () { drop.classList.remove("drag"); }); });

        var textArea = box.querySelector("[data-text]");
        var sample = box.querySelector("#reportSample");
        if (sample && textArea) {
            sample.addEventListener("click", function () { textArea.value = SAMPLE; input.value = ""; show(); textArea.focus(); });
        }

        box.addEventListener("submit", function (event) {
            event.preventDefault();
            var file = input.files && input.files[0];
            var text = textArea ? textArea.value.trim() : "";
            if (!file && text.length < 10) {
                showMessage(type === "report" ? "Add a photo or PDF of the report, or paste its text." :
                    "Add a photo of your " + (type === "mri" ? "MRI" : "X-ray") + " first.");
                input.focus();
                return;
            }
            if (file && file.size > MAX_UPLOAD_BYTES) {
                showMessage("This file is larger than 10 MB. Please upload a smaller photo or PDF " +
                    "(a phone photo is usually 2 to 5 MB), or paste the report text.");
                return;
            }
            currentPreview = file ? (url || "") : "";
            var body = new FormData();
            if (file) body.append("file", file);
            if (text && !file) body.append("text", text);
            body.append("scan_type", type);
            send(body, button, file ? "Reading… (can take 20 seconds)" : "Explaining…", idleText);
        });
    });

})();
