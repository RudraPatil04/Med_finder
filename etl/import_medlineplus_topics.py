"""
Build backend/data/medlineplus_conditions.json from a MedlinePlus health topics XML file.

One-time, offline step. Download the XML yourself (public domain, U.S. National Library
of Medicine), then run:

    python -m etl.import_medlineplus_topics --xml mplus_topics_2026-11-28.xml

The latest file name is listed on https://medlineplus.gov/xml.html. Nothing is fetched by
this script, and no database table is touched. Only English topics that belong to at least
one body-system / condition group are kept; tests, insurance, wellness and drug-therapy
topics are left out. Sentences that state an amount (mg, mcg, ml, IU) are dropped, so the
saved guides never carry a dose.
"""

import argparse
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "backend" / "data" / "medlineplus_conditions.json"

# Groups that describe a condition or a body system. A topic needs at least one.
CONDITION_GROUPS = {
    "Infections", "Brain and Nerves", "Blood, Heart and Circulation", "Digestive System",
    "Bones, Joints and Muscles", "Female Reproductive System", "Cancers",
    "Skin, Hair and Nails", "Genetics/Birth Defects", "Immune System", "Injuries and Wounds",
    "Lungs and Breathing", "Endocrine System", "Mental Health and Behavior", "Symptoms",
    "Ear, Nose and Throat", "Mouth and Teeth", "Poisoning, Toxicology, Environmental Health",
    "Substance Use and Disorders", "Metabolic Problems", "Eyes and Vision",
    "Kidneys and Urinary System", "Male Reproductive System", "Diabetes Mellitus",
    "Sexual Health Issues", "Pregnancy and Reproduction",
}

# Everyday Indian-English words that MedlinePlus does not list as synonyms.
EXTRA_ALIASES = {
    "Diabetes": ["sugar", "sugar disease", "madhumeh"],
    "High Blood Pressure": ["bp", "high bp", "blood pressure"],
    "Low Blood Pressure": ["low bp"],
    "Tuberculosis": ["tb"],
    "Hemorrhoids": ["piles", "bawaseer"],
    "Chickenpox": ["chicken pox"],
    "Kidney Stones": ["stone in kidney", "pathri"],
    "Stroke": ["paralysis attack", "brain stroke"],
    "Thyroid Diseases": ["thyroid"],
}

DOSE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:mg|mcg|µg|ml|milligrams?|micrograms?|IU|international units)\b",
                  re.IGNORECASE)
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def strip_doses(text):
    """Drop every sentence that states an amount of a substance."""
    kept = [s for s in SENTENCE.split(text) if not DOSE.search(s)]
    return " ".join(kept).strip()


class _Summary(HTMLParser):
    """MedlinePlus summary HTML -> [{heading, blocks: [{"p": str} | {"ul": [str]}]}]."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = [{"heading": None, "blocks": []}]
        self.buf, self.mode, self.items, self.skip, self.credit = [], None, None, 0, None
        self.p_class = None

    def handle_starttag(self, tag, attrs):
        if tag in ("table", "img"):
            self.skip += tag == "table"
            return
        if self.skip:
            return
        if tag in ("h2", "h3", "h4"):
            self._flush()
            self.mode = "h"
        elif tag == "p":
            self._flush()
            self.mode = "p"
            self.p_class = dict(attrs).get("class")
        elif tag == "ul" or tag == "ol":
            self._flush()
            self.items = []
        elif tag == "li":
            self.buf = []
            self.mode = "li"
        elif tag == "br":
            self.buf.append(" ")

    def handle_endtag(self, tag):
        if tag == "table":
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        text = " ".join("".join(self.buf).split())
        if tag in ("h2", "h3", "h4") and self.mode == "h":
            if text:
                self.sections.append({"heading": text, "blocks": []})
            self.buf, self.mode = [], None
        elif tag == "p" and self.mode == "p":
            if self.p_class is not None and re.match(r"^[A-Z][A-Za-z ]*:", text):
                self.credit = text          # e.g. "NIH: National Cancer Institute"
            else:
                self._add({"p": text})
            self.buf, self.mode = [], None
        elif tag == "li" and self.mode == "li":
            text = strip_doses(text)
            if text and self.items is not None:
                self.items.append(text)
            self.buf, self.mode = [], None
        elif tag in ("ul", "ol") and self.items is not None:
            if self.items:
                self.sections[-1]["blocks"].append({"ul": self.items})
            self.items = None

    def handle_data(self, data):
        if not self.skip and self.mode:
            self.buf.append(data)

    def _flush(self):
        if self.mode == "p":
            self._add({"p": " ".join("".join(self.buf).split())})
        self.buf, self.mode = [], None

    def _add(self, block):
        text = strip_doses(block["p"])
        if text:
            self.sections[-1]["blocks"].append({"p": text})

    def result(self):
        self._flush()
        return [s for s in self.sections if s["blocks"]]


def parse_summary(markup):
    parser = _Summary()
    parser.feed(markup or "")
    parser.close()
    return parser.result(), parser.credit


PREVENT_HEADING = re.compile(
    r"\bprevent|how can i (?:lower|reduce|avoid|protect|keep)|reduce (?:your|the) risk|lower (?:your|the) risk|"
    r"avoid (?:getting|catching|spreading)|how can .* be (?:avoided|reduced)", re.IGNORECASE)
DOCTOR_HEADING = re.compile(
    r"when (?:should|do|does|to|is it time)\b.*(?:see|call|get|seek|talk|contact|need|go)|"
    r"(?:see|call|talk to) (?:a|your) (?:health care provider|doctor)|warning signs|"
    r"when .*(?:emergency|medical help|health care provider)", re.IGNORECASE)
DOCTOR_PARAGRAPH = re.compile(
    r"\b(?:see|call|talk to|contact|visit|ask) (?:a |your |the )?(?:health care provider|doctor|provider)\b|"
    r"\bget (?:medical|emergency)(?: help| care| attention)\b|\bseek (?:medical|emergency)\b|"
    r"\bgo to (?:the|an) (?:emergency|hospital|er\b)|\bcall (?:911|112|an ambulance)\b|"
    r"\bimmediate(?:ly)? (?:medical|emergency)", re.IGNORECASE)
NUMBER_911 = re.compile(r"\b911\b")


def adapt_emergency_number(text):
    """MedlinePlus is written for the U.S.; India's national emergency number is 112."""
    return NUMBER_911.sub("112", text)


def _map_text(blocks, fn):
    out = []
    for block in blocks:
        out.append({"p": fn(block["p"])} if "p" in block else {"ul": [fn(i) for i in block["ul"]]})
    return out


def split_sections(sections):
    """
    Pull sourced prevention and see-a-doctor text out of a topic.

    Sections whose heading asks about prevention or when to get help move to their own lists.
    Inside other sections, a whole paragraph that tells the reader to see a provider or get
    medical help moves too (with the bullet list it introduces). Nothing is written by us.
    """
    main, prevention, see_doctor = [], [], []
    for section in sections:
        heading = section["heading"] or ""
        if heading and PREVENT_HEADING.search(heading) and not DOCTOR_HEADING.search(heading):
            prevention.append(section)
            continue
        if heading and DOCTOR_HEADING.search(heading):
            see_doctor.append(section)
            continue
        keep, moved, i = [], [], 0
        blocks = section["blocks"]
        while i < len(blocks):
            block = blocks[i]
            if "p" in block and len(block["p"]) < 600 and DOCTOR_PARAGRAPH.search(block["p"]):
                moved.append(block)
                if block["p"].rstrip().endswith(":") and i + 1 < len(blocks) and "ul" in blocks[i + 1]:
                    moved.append(blocks[i + 1])
                    i += 1
            else:
                keep.append(block)
            i += 1
        if moved:
            see_doctor.append({"heading": None, "blocks": moved})
        if keep:
            main.append({"heading": heading or None, "blocks": keep})
    return main, prevention, see_doctor


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def build(xml_path, edition):
    root = ET.parse(xml_path).getroot()
    topics = []
    for topic in root.findall("health-topic"):
        if topic.get("language") != "English":
            continue
        groups = [g.text.strip() for g in topic.findall("group") if g.text]
        clinical = [g for g in groups if g in CONDITION_GROUPS]
        if not clinical:
            continue
        title = topic.get("title").strip()
        sections, credit = parse_summary(topic.findtext("full-summary"))
        if not sections:
            continue
        adapted = any(NUMBER_911.search(json.dumps(sec)) for sec in sections)
        sections, prevention, see_doctor = split_sections(sections)
        if adapted:
            sections, prevention, see_doctor = [
                [{"heading": sec["heading"], "blocks": _map_text(sec["blocks"], adapt_emergency_number)}
                 for sec in group] for group in (sections, prevention, see_doctor)]
        aliases = []
        for node in topic.findall("also-called") + topic.findall("see-reference"):
            name = " ".join((node.text or "").split())
            if name and norm(name) != norm(title) and name not in aliases:
                aliases.append(name)
        aliases += EXTRA_ALIASES.get(title, [])
        topics.append({
            "id": "mp_" + slug(title),
            "name": title,
            "category": clinical[0],
            "groups": groups,
            "also_called": aliases,
            "meta": html.unescape(topic.get("meta-desc") or "").strip(),
            "sections": sections,
            "prevention": prevention,
            "see_doctor": see_doctor,
            "emergency_number_adapted": adapted,
            "credit": credit,
            "url": topic.get("url"),
        })
    topics.sort(key=lambda t: t["name"].casefold())
    return {
        "source": "MedlinePlus Health Topics, U.S. National Library of Medicine",
        "source_url": "https://medlineplus.gov/xml.html",
        "edition": edition,
        "imported_on": date.today().isoformat(),
        "license": "MedlinePlus health topic summaries are produced by NLM and are in the public domain.",
        "count": len(topics),
        "topics": topics,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--xml", required=True, help="mplus_topics_YYYY-MM-DD.xml")
    parser.add_argument("--edition", help="edition date; read from the file name when omitted")
    parser.add_argument("--out", default=str(OUTPUT))
    args = parser.parse_args(argv)
    edition = args.edition or (re.search(r"\d{4}-\d{2}-\d{2}", Path(args.xml).name) or [None])[0]
    data = build(args.xml, edition)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Saved {data['count']} topics (edition {edition}) to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
