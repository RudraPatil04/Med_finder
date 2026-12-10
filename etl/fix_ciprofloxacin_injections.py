"""
============================================================
MED FINDER
ETL MODULE : FIX CIPROFLOXACIN INJECTIONS

Purpose:
Ciprofloxacin injections and infusions (Ciprobid 200mg Infusion,
Mahacip 500mg Infusion, Gercip 200mg Injection, ...) are stored with the
ingredient "Ofloxacin", so their medicine page lists ofloxacin products, or
nothing, instead of other ciprofloxacin products.

The source dataset is right: its listing text says
"...Zydus CadilaCiprofloxacin (200mg)". The error comes from the database
build. `repair_compositions()` in etl/extract_fields.py rebuilds the first
ingredient name from the end of "<manufacturer><ingredient>", and prefers a
frequent ingredient name. "Ciprofloxacin" ends in "...ofloxacin", and
"ofloxacin" is far more frequent as a recorded name, so it wins
(CLAUDE.md problem 6b).

This tool corrects injection / infusion rows only, and only when the
evidence is clear:

  - the row's form is Injection or Infusion;
  - its only recorded ingredient is ofloxacin;
  - every dataset entry with the same "Medicine Name" lists exactly one
    ingredient, ciprofloxacin, with a plain mg/g amount;
  - that amount equals the recorded ofloxacin amount;
  - the brand is not a known dataset error (Cefobang is a cephalosporin
    listed as ciprofloxacin).

It also fills two ciprofloxacin infusions that have no ingredients at all
because the dataset gives a concentration instead of a dose
(cipLOX 0.2%w/v Injection, Alcipro IV Infusion: "bottle of 100 ml",
"Ciprofloxacin (0.2% w/v)" / "(2mg/ml)"). 0.2% w/v is 2 mg per ml, so a
100 ml bottle holds 200 mg; the row is recorded as Ciprofloxacin (200mg),
strength 200mg, which is how the other 200 mg bottles are recorded. Only
these two concentrations and a stated bottle volume are accepted.

Genuine ofloxacin injections (Oflochem 200mg Infusion, ...) say ofloxacin
in the dataset and are never touched. Other forms are left as they are,
except tablets when --tablets is given (added 2026-12-08): Ciprobid 500,
Ciplox, Cifran ... tablets carry the same build error and are corrected under
exactly the same evidence rules (single ingredient, every dataset entry of
that name says ciprofloxacin, same mg amount).

Dry run by default. --apply copies the database first.

Usage:
    python -m etl.fix_ciprofloxacin_injections
    python -m etl.fix_ciprofloxacin_injections --apply
    python -m etl.fix_ciprofloxacin_injections --tablets            (dry run, tablets too)
    python -m etl.fix_ciprofloxacin_injections --tablets --apply

Undo: restore the backup printed by --apply. Corrected rows carry
composition_source = 'Source dataset listing text (ciprofloxacin fix)'.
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

COMPOSITION_SOURCE = "Source dataset listing text (ciprofloxacin fix)"
INJECTABLE_FORMS = ("injection", "infusion")
TABLET_FORMS = ("tablet",)
# Brands the dataset lists as ciprofloxacin although they are not.
KNOWN_DATASET_ERRORS = ("cefobang",)

_INJECTABLE_NAME = re.compile(r"\b(?:injection|infusion)\b", re.I)
_TABLET_NAME = re.compile(r"\btablets?\b", re.I)
_QUINOLONE = re.compile(r"(ciprofloxacin|ofloxacin)\s*\(([^)]*)\)", re.I)
_AMOUNT = re.compile(r"^(\d+(?:\.\d+)?)\s*(mcg|mg|gm|g)$", re.I)
_UNIT_MG = {"mcg": 0.001, "mg": 1.0, "g": 1000.0, "gm": 1000.0}
# concentrations accepted for a bottle, in mg per ml
_CONCENTRATION_MG_PER_ML = {"0.2% w/v": 2.0, "0.2%w/v": 2.0, "2mg/ml": 2.0, "2 mg/ml": 2.0}
_BOTTLE_ML = re.compile(r"bottle of (\d+(?:\.\d+)?)\s*ml\b", re.I)


# ============================================================
# Parsing (pure functions, tested offline)
# ============================================================

def to_mg(amount):
    match = _AMOUNT.match(str(amount or "").strip())
    if not match:
        return None
    return round(float(match.group(1)) * _UNIT_MG[match.group(2).casefold()], 6)


def listing_quinolone(product_text):
    """Return (drug, amount, bottle ml or None) from a scraped listing, or None.

    Only a single-ingredient listing counts: "...Cipla LtdCiprofloxacin (200mg)ADD".
    A "+" after the drug (a combination) or more than one quinolone gives None.
    """
    text = str(product_text or "")
    matches = list(_QUINOLONE.finditer(text))
    if len(matches) != 1:
        return None
    match = matches[0]
    if "+" in text[match.end():] or re.search(r"\+\s*$", text[:match.start()]):
        return None
    # "...LtdCiprofloxacin" -> ciprofloxacin; "...LtdOfloxacin" -> ofloxacin.
    # A brand that only ends in "ofloxacin" cannot hide "cipro" in front of it,
    # because the regex is greedy from the left: "Ciprofloxacin" always wins.
    bottle = _BOTTLE_ML.search(text[:match.start()])
    return match.group(1).casefold(), match.group(2).strip(), (float(bottle.group(1)) if bottle else None)


def bottle_dose_mg(amount, bottle_ml):
    """Total mg in the bottle for an accepted concentration, else None."""
    per_ml = _CONCENTRATION_MG_PER_ML.get(re.sub(r"\s+", " ", str(amount or "").strip()).casefold())
    if per_ml is None or not bottle_ml:
        return None
    return round(per_ml * bottle_ml, 6)


def mg_label(mg):
    return f"{int(mg)}mg" if float(mg).is_integer() else f"{mg:g}mg"


def is_known_error(medicine_name):
    name = str(medicine_name or "").casefold()
    return any(name.startswith(brand) for brand in KNOWN_DATASET_ERRORS)


# ============================================================
# Source dataset
# ============================================================

def load_source_listings(csv_path, include_tablets=False):
    """{medicine name: set of (drug, amount) or None} for injectable (and tablet) rows."""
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
            if not name:
                continue
            if not (_INJECTABLE_NAME.search(name)
                    or (include_tablets and _TABLET_NAME.search(name))):
                continue
            found.setdefault(name, set()).add(listing_quinolone(row[text_col]))
    return found


def unfilled_rows(connection):
    """Injectable rows with no composition and no ingredient rows."""
    placeholders = ",".join("?" * len(INJECTABLE_FORMS))
    return connection.execute(
        f"""SELECT m.id, m.medicine_name, m.brand_name, m.strength, m.dosage_form,
                   m.release_type, m.pack_size, m.composition
            FROM medicines m
            WHERE lower(coalesce(m.dosage_form, '')) IN ({placeholders})
              AND coalesce(m.composition_complete, 0) = 0
              AND trim(coalesce(m.composition, '')) = ''
              AND NOT EXISTS (SELECT 1 FROM medicine_ingredients i WHERE i.medicine_id = m.id)
            ORDER BY m.id""",
        INJECTABLE_FORMS,
    ).fetchall()


# ============================================================
# Plan / apply
# ============================================================

def candidate_rows(connection, forms=INJECTABLE_FORMS):
    placeholders = ",".join("?" * len(forms))
    return connection.execute(
        f"""SELECT m.id, m.medicine_name, m.brand_name, m.strength, m.dosage_form,
                   m.release_type, m.pack_size, m.composition,
                   i.ingredient_strength, i.ingredient_strength_norm
            FROM medicines m
            JOIN medicine_ingredients i ON i.medicine_id = m.id
            WHERE lower(coalesce(m.dosage_form, '')) IN ({placeholders})
              AND i.ingredient_name_norm = 'ofloxacin'
              AND (SELECT count(*) FROM medicine_ingredients j WHERE j.medicine_id = m.id) = 1
            ORDER BY m.id""",
        tuple(forms),
    ).fetchall()


def plan_fix(connection, source, include_tablets=False):
    """Return (plan, skipped Counter, genuine ofloxacin count)."""
    plan, skipped, genuine = [], Counter(), 0
    forms = INJECTABLE_FORMS + (TABLET_FORMS if include_tablets else ())
    for row in candidate_rows(connection, forms):
        listings = source.get((row["medicine_name"] or "").strip())
        if not listings:
            skipped["not in the dataset"] += 1
            continue
        if None in listings or len(listings) > 1:
            skipped["dataset entries unclear or disagree"] += 1
            continue
        drug, amount, _ = next(iter(listings))
        if drug == "ofloxacin":
            genuine += 1
            continue
        if is_known_error(row["medicine_name"]):
            skipped["known dataset error"] += 1
            continue
        listed_mg = to_mg(amount)
        if listed_mg is None:
            skipped["amount is not a plain mg/g dose"] += 1
            continue
        if listed_mg != to_mg(row["ingredient_strength_norm"]):
            skipped["amount disagrees with recorded strength"] += 1
            continue
        strength = row["ingredient_strength"]
        composition = f"Ciprofloxacin ({strength})"
        parsed = parse_composition(composition)
        if len(parsed) != 1 or parsed[0]["ingredient_name_norm"] != "ciprofloxacin":
            skipped["composition not parseable"] += 1
            continue
        plan.append({
            "kind": "relabel",
            "medicine_id": row["id"],
            "medicine_name": row["medicine_name"],
            "old_composition": row["composition"],
            "new_strength": None,
            "composition": composition,
            "ingredient": parsed[0],
            "product_key": make_product_key(
                row["medicine_name"], row["brand_name"], row["strength"], row["dosage_form"],
                composition, row["release_type"], row["pack_size"],
            ),
        })
    for row in unfilled_rows(connection):
        listings = source.get((row["medicine_name"] or "").strip())
        if not listings or None in listings or len(listings) > 1:
            continue
        drug, amount, bottle_ml = next(iter(listings))
        if drug != "ciprofloxacin" or is_known_error(row["medicine_name"]):
            continue
        dose = bottle_dose_mg(amount, bottle_ml)
        if dose is None:
            skipped["no ingredients; amount not convertible"] += 1
            continue
        strength = mg_label(dose)
        composition = f"Ciprofloxacin ({strength})"
        parsed = parse_composition(composition)
        plan.append({
            "kind": "fill",
            "medicine_id": row["id"],
            "medicine_name": row["medicine_name"],
            "old_composition": row["composition"] or f"(none; listed {amount}, bottle of {bottle_ml:g} ml)",
            "new_strength": strength,
            "composition": composition,
            "ingredient": parsed[0],
            "product_key": make_product_key(
                row["medicine_name"], row["brand_name"], strength, row["dosage_form"],
                composition, row["release_type"], row["pack_size"],
            ),
        })
    return plan, skipped, genuine


def apply_fix(connection, plan):
    """Write the plan in one transaction; rows changed meanwhile are left alone."""
    written = 0
    with connection:
        for item in plan:
            if item["kind"] == "fill":
                written += _apply_fill(connection, item)
                continue
            cursor = connection.execute(
                """UPDATE medicine_ingredients
                   SET ingredient_name = ?, ingredient_name_norm = ?
                   WHERE medicine_id = ? AND ingredient_name_norm = 'ofloxacin'""",
                (item["ingredient"]["ingredient_name"], item["ingredient"]["ingredient_name_norm"],
                 item["medicine_id"]),
            )
            if cursor.rowcount != 1:
                continue
            connection.execute(
                """UPDATE medicines
                   SET composition = ?, composition_complete = 1, composition_source = ?,
                       product_key = ?
                   WHERE id = ?""",
                (item["composition"], COMPOSITION_SOURCE, item["product_key"], item["medicine_id"]),
            )
            written += 1
    return written


def _apply_fill(connection, item):
    cursor = connection.execute(
        """UPDATE medicines
           SET composition = ?, composition_complete = 1, composition_source = ?,
               strength = ?, product_key = ?
           WHERE id = ? AND coalesce(composition_complete, 0) = 0
             AND trim(coalesce(composition, '')) = ''
             AND NOT EXISTS (SELECT 1 FROM medicine_ingredients i WHERE i.medicine_id = medicines.id)""",
        (item["composition"], COMPOSITION_SOURCE, item["new_strength"], item["product_key"],
         item["medicine_id"]),
    )
    if cursor.rowcount != 1:
        return 0
    ingredient = item["ingredient"]
    connection.execute(
        "INSERT INTO medicine_ingredients(medicine_id, ingredient_name, ingredient_name_norm, "
        "ingredient_strength, ingredient_strength_norm) VALUES (?, ?, ?, ?, ?)",
        (item["medicine_id"], ingredient["ingredient_name"], ingredient["ingredient_name_norm"],
         ingredient["ingredient_strength"], ingredient["ingredient_strength_norm"]),
    )
    return 1


def ensure_composition_source_column(connection):
    columns = {row[1] for row in connection.execute("PRAGMA table_info(medicines)")}
    if "composition_source" not in columns:
        connection.execute("ALTER TABLE medicines ADD COLUMN composition_source TEXT")
        connection.commit()


def backup_database(db_path):
    db_path = Path(db_path)
    target = db_path.with_name(f"{db_path.stem}.before-cipro-fix-{datetime.now():%Y%m%d-%H%M%S}.db")
    shutil.copy2(db_path, target)
    return target


# ============================================================
# CLI
# ============================================================

def report(plan, skipped, genuine):
    print(f"Ciprofloxacin rows to correct : {sum(1 for i in plan if i['kind'] == 'relabel')}")
    print(f"Ciprofloxacin rows to fill    : {sum(1 for i in plan if i['kind'] == 'fill')}")
    print(f"Real ofloxacin rows (kept)    : {genuine}")
    if skipped:
        print("Skipped:")
        for reason, count in skipped.most_common():
            print(f"  {reason:<40} {count:>4}")
    if plan:
        print("Rows:")
    for item in plan:
        extra = f" (strength -> {item['new_strength']})" if item["new_strength"] else ""
        print(f"  {item['medicine_id']:>7}  {item['medicine_name']}: "
              f"{item['old_composition']}  ->  {item['composition']}{extra}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the rows (default: dry run)")
    parser.add_argument("--db", default=str(MEDICINE_DATABASE), help="database file")
    parser.add_argument("--csv", default=str(ORIGINAL_DATASET), help="source dataset (tab-separated)")
    parser.add_argument("--tablets", action="store_true",
                        help="also correct tablets (Ciprobid, Ciplox, Cifran ...)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for path, label in ((args.db, "database"), (args.csv, "source dataset")):
        if not Path(path).is_file():
            raise SystemExit(f"Missing {label}: {path}")

    source = load_source_listings(args.csv, include_tablets=args.tablets)
    connection = sqlite3.connect(args.db)
    connection.row_factory = sqlite3.Row
    try:
        plan, skipped, genuine = plan_fix(connection, source, include_tablets=args.tablets)
        report(plan, skipped, genuine)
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
        print(f"Rows written: {apply_fix(connection, plan)}")
    finally:
        connection.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
