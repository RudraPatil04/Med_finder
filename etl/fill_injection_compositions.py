"""
============================================================
MED FINDER
ETL MODULE : FILL INJECTION COMPOSITIONS

Purpose:
Some injection rows came out of the source dataset with no composition,
so they match nothing on the medicine page (found 2026-12-08 for
gentamicin, amikacin, meropenem, piperacillin + tazobactam, vancomycin,
clindamycin, ciprofloxacin and cefoperazone + sulbactam).

The composition is not missing from the source: the dataset's
"Product Name" column holds the whole scraped listing, e.g.

    Gentacip 40mg InjectionMRP?8.91Prescription Requiredvial of 2 ml
    InjectionCipla LtdGentamicin (40mg)not available

but the build never copied it into `composition`. This tool reads that
listing text back for seven of those drugs only. Nothing is guessed from a
brand name:

  - only injection / infusion rows with no composition and no
    ingredient rows are touched; complete rows are never overwritten;
  - the row's medicine name must equal the dataset's "Medicine Name",
    and every dataset entry with that name must give the same
    composition (otherwise the row is skipped as ambiguous);
  - every ingredient must be one of the seven drugs or their usual
    partner (sulbactam, tazobactam); anything else (cefepime, edetate,
    ...) is skipped;
  - a recorded `strength` must agree with the listed amounts, or the
    row is skipped. An empty strength is filled only when every amount
    is written in the product name ("Namikacin 500 Injection").

Dry run by default. --apply copies the database first.

Usage:
    python -m etl.fill_injection_compositions
    python -m etl.fill_injection_compositions --sample 30
    python -m etl.fill_injection_compositions --apply

Undo: restore the backup printed by --apply. Filled rows carry
composition_source = 'Source dataset listing text'.
============================================================
"""

import argparse
import csv
import re
import shutil
import sqlite3
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.append(str(ROOT_DIR))

from backend.config import MEDICINE_DATABASE, ORIGINAL_DATASET
from backend.medicine_data import make_product_key, parse_composition

COMPOSITION_SOURCE = "Source dataset listing text"

# normalized ingredient name -> the drug it belongs to (for the report)
TARGET_INGREDIENTS = {
    "gentamicin": "gentamicin",
    "gentamycin": "gentamicin",
    "amikacin": "amikacin",
    "meropenem": "meropenem",
    "piperacillin": "piperacillin",
    "vancomycin": "vancomycin",
    "clindamycin": "clindamycin",
    "cefoperazone": "cefoperazone",
}
# Ciprofloxacin is left out on purpose: the only injection it would fill
# ("Cefobang 1.5gm" -> "Ciprofloxacin (1.5gm)") is a dataset error, and the
# other ciprofloxacin injections are already stored, wrongly, as ofloxacin
# (CLAUDE.md problem 6b), which this tool does not touch.

# Partners that may appear next to a target drug. Spelled as in the dataset
# ("Tazobactum") and correctly, so both are recognised.
PARTNER_INGREDIENTS = {"sulbactam", "tazobactam", "tazobactum"}

INJECTABLE_FORMS = ("injection", "infusion")
_INJECTABLE_NAME = re.compile(r"\b(?:injection|infusion)\b", re.I)
_TARGET_START = re.compile(
    r"(?:" + "|".join(sorted(TARGET_INGREDIENTS, key=len, reverse=True)) + r")[A-Za-z ]*\(",
    re.I,
)
_AMOUNT = re.compile(r"^(\d+(?:\.\d+)?)\s*(mcg|mg|gm|g)$", re.I)
_UNIT_MG = {"mcg": 0.001, "mg": 1.0, "g": 1000.0, "gm": 1000.0}


# ============================================================
# Parsing (pure functions, tested offline)
# ============================================================

def extract_listing_composition(product_text):
    """Return the `Drug (amount) + ...` part of a scraped listing, or None.

    The composition starts at the first target drug that is followed by an
    amount in brackets (a brand such as "StayHappi Amikacin 100mg" is not),
    and ends at the last closing bracket ("...(40mg)not available").
    """
    text = str(product_text or "")
    match = _TARGET_START.search(text)
    if not match:
        return None
    segment = text[match.start():]
    end = segment.rfind(")")
    if end < 0:
        return None
    return segment[:end + 1].strip()


def allowed_ingredients(parsed):
    """Only the target drugs and their partners, with at least one target drug."""
    names = {item["ingredient_name_norm"] for item in parsed}
    if not names or not names & set(TARGET_INGREDIENTS):
        return False
    return names <= set(TARGET_INGREDIENTS) | PARTNER_INGREDIENTS


def _to_mg(amount):
    match = _AMOUNT.match(str(amount or "").strip())
    if not match:
        return None
    return round(float(match.group(1)) * _UNIT_MG[match.group(2).casefold()], 6)


def strength_agrees(strength, parsed):
    """True when every part of the strength column is a listed amount (or their total)."""
    amounts = [_to_mg(item["ingredient_strength"]) for item in parsed]
    if None in amounts:
        return False
    remaining = list(amounts)
    parts = [part for part in re.split(r"\s*/\s*", str(strength or "").strip()) if part]
    if not parts:
        return False
    values = [_to_mg(part) for part in parts]
    if None in values:
        return False
    if len(values) == 1 and len(amounts) > 1 and abs(values[0] - sum(amounts)) < 1e-6:
        return True  # "Piperacef T 4.5gm" = 4000 mg + 500 mg
    for value in values:
        hit = next((amount for amount in remaining if abs(amount - value) < 1e-6), None)
        if hit is None:
            return False
        remaining.remove(hit)
    return True


def strength_from_name(medicine_name, parsed):
    """Fill an empty strength only when every listed amount is written in the name."""
    numbers = set(re.findall(r"\d+(?:\.\d+)?", str(medicine_name or "")))
    pieces = []
    for item in parsed:
        match = _AMOUNT.match(item["ingredient_strength"])
        if not match or match.group(1) not in numbers:
            return None
        pieces.append(item["ingredient_strength"])
    return "/".join(pieces) if pieces else None


def listing_record(composition):
    """Parse a listing composition; return (canonical text, parsed) or (None, reason)."""
    brackets = re.findall(r"\(([^)]*)\)", composition)
    if brackets and not all(_AMOUNT.match(text.strip()) for text in brackets):
        # "(150mg/ml)", "(250mg/2ml)", "(0.2% w/v)", "(NA)": a concentration or no amount
        return None, "amount is not a plain mcg/mg/g dose"
    parsed = parse_composition(composition)
    if not parsed:
        return None, "composition not parseable"
    if not allowed_ingredients(parsed):
        return None, "other ingredients"
    if any(_to_mg(item["ingredient_strength"]) is None for item in parsed):
        return None, "amount not in mcg/mg/g"
    # keep the dataset's own component order, as other rows do
    ordered = []
    for component in re.split(r"\s*\+\s*", composition):
        ordered.append(re.sub(r"\s+", " ", component).strip())
    return " + ".join(ordered), parsed


# ============================================================
# Source dataset
# ============================================================

def load_source_compositions(csv_path):
    """{medicine name: set of listing compositions} for injectable target rows."""
    found = {}
    with open(csv_path, encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, [])
        try:
            text_col, name_col = header.index("Product Name"), header.index("Medicine Name")
        except ValueError:
            raise SystemExit(f"Unexpected dataset header: {header}")
        for row in reader:
            if len(row) <= max(text_col, name_col):
                continue
            name = row[name_col].strip()
            if not name or not _INJECTABLE_NAME.search(name):
                continue
            composition = extract_listing_composition(row[text_col])
            if composition:
                found.setdefault(name, set()).add(composition)
    return found


# ============================================================
# Plan / apply
# ============================================================

def candidate_rows(connection):
    placeholders = ",".join("?" * len(INJECTABLE_FORMS))
    return connection.execute(
        f"""SELECT m.id, m.medicine_name, m.brand_name, m.strength, m.dosage_form,
                   m.release_type, m.pack_size
            FROM medicines m
            WHERE lower(coalesce(m.dosage_form, '')) IN ({placeholders})
              AND coalesce(m.composition_complete, 0) = 0
              AND trim(coalesce(m.composition, '')) = ''
              AND NOT EXISTS (SELECT 1 FROM medicine_ingredients i WHERE i.medicine_id = m.id)
            ORDER BY m.id""",
        INJECTABLE_FORMS,
    ).fetchall()


def plan_fill(connection, source):
    """Return (plan, skipped Counter)."""
    plan, skipped = [], Counter()
    for row in candidate_rows(connection):
        compositions = source.get((row["medicine_name"] or "").strip())
        if not compositions:
            continue  # not one of the target drugs (or not in the dataset)
        if len(compositions) > 1:
            skipped["dataset gives different compositions"] += 1
            continue
        composition, parsed = listing_record(next(iter(compositions)))
        if composition is None:
            skipped[parsed] += 1
            continue
        strength = row["strength"]
        new_strength = None
        if str(strength or "").strip():
            if not strength_agrees(strength, parsed):
                skipped["strength disagrees with listing"] += 1
                continue
        else:
            new_strength = strength_from_name(row["medicine_name"], parsed)
        final_strength = new_strength or strength
        drugs = sorted({TARGET_INGREDIENTS[i["ingredient_name_norm"]] for i in parsed
                        if i["ingredient_name_norm"] in TARGET_INGREDIENTS})
        plan.append({
            "medicine_id": row["id"],
            "medicine_name": row["medicine_name"],
            "drug": drugs[0] if len(drugs) == 1 else " / ".join(drugs),
            "composition": composition,
            "old_strength": strength,
            "new_strength": new_strength,
            "ingredients": parsed,
            "product_key": make_product_key(
                row["medicine_name"], row["brand_name"], final_strength, row["dosage_form"],
                composition, row["release_type"], row["pack_size"],
            ),
        })
    return plan, skipped


def apply_fill(connection, plan):
    """Write the plan in one transaction; rows filled meanwhile are left alone."""
    written = 0
    with connection:
        for item in plan:
            cursor = connection.execute(
                """UPDATE medicines
                   SET composition = ?, composition_complete = 1, composition_source = ?,
                       strength = coalesce(nullif(trim(coalesce(strength, '')), ''), ?),
                       product_key = ?
                   WHERE id = ? AND coalesce(composition_complete, 0) = 0
                     AND trim(coalesce(composition, '')) = ''""",
                (item["composition"], COMPOSITION_SOURCE, item["new_strength"],
                 item["product_key"], item["medicine_id"]),
            )
            if cursor.rowcount != 1:
                continue
            connection.executemany(
                "INSERT INTO medicine_ingredients(medicine_id, ingredient_name, ingredient_name_norm, "
                "ingredient_strength, ingredient_strength_norm) VALUES (?, ?, ?, ?, ?)",
                [(item["medicine_id"], i["ingredient_name"], i["ingredient_name_norm"],
                  i["ingredient_strength"], i["ingredient_strength_norm"]) for i in item["ingredients"]],
            )
            written += 1
    return written


def ensure_composition_source_column(connection):
    columns = {row[1] for row in connection.execute("PRAGMA table_info(medicines)")}
    if "composition_source" not in columns:
        connection.execute("ALTER TABLE medicines ADD COLUMN composition_source TEXT")
        connection.commit()


def backup_database(db_path):
    db_path = Path(db_path)
    target = db_path.with_name(f"{db_path.stem}.before-injection-fill-{datetime.now():%Y%m%d-%H%M%S}.db")
    shutil.copy2(db_path, target)
    return target


# ============================================================
# CLI
# ============================================================

def report(plan, skipped, sample):
    by_drug = Counter(item["drug"] for item in plan)
    print(f"Rows to fill            : {len(plan)}")
    for drug, count in sorted(by_drug.items()):
        print(f"  {drug:<34} {count:>4}")
    print(f"Strengths filled from name: {sum(1 for item in plan if item['new_strength'])}")
    print(f"Left without a strength   : "
          f"{sum(1 for item in plan if not (item['new_strength'] or item['old_strength']))}")
    if skipped:
        print("Skipped:")
        for reason, count in skipped.most_common():
            print(f"  {reason:<34} {count:>4}")
    if plan and sample:
        print("\nSample:")
        step = max(1, len(plan) // sample)
        for item in plan[::step][:sample]:
            strength = item["new_strength"] and f" (strength -> {item['new_strength']})" or ""
            print(f"  {item['medicine_id']:>7}  {item['medicine_name']}  ->  {item['composition']}{strength}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the rows (default: dry run)")
    parser.add_argument("--db", default=str(MEDICINE_DATABASE), help="database file")
    parser.add_argument("--csv", default=str(ORIGINAL_DATASET), help="source dataset (tab-separated)")
    parser.add_argument("--sample", type=int, default=20, help="rows to print")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for path, label in ((args.db, "database"), (args.csv, "source dataset")):
        if not Path(path).is_file():
            raise SystemExit(f"Missing {label}: {path}")

    source = load_source_compositions(args.csv)
    connection = sqlite3.connect(args.db)
    connection.row_factory = sqlite3.Row
    try:
        plan, skipped = plan_fill(connection, source)
        report(plan, skipped, args.sample)
        if not args.apply:
            print("\nDry run. Re-run with --apply to write these rows (the database is copied first).")
            return 0
        if not plan:
            print("\nNothing to write.")
            return 0
        connection.close()
        print(f"\nBacked up the database to {backup_database(args.db)}")
        connection = sqlite3.connect(args.db)
        connection.row_factory = sqlite3.Row
        ensure_composition_source_column(connection)
        print(f"Rows written: {apply_fill(connection, plan)}")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
