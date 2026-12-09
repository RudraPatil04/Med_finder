"""Forms a generic (salt) search is listed in.

A search for "amoxicillin" returns 20 rows, and the form ordering puts tablets
first, so capsules, syrups and injections of the same salt never appear. This
module adds, next to those unchanged results:

* ``form_overview(keyword)``: how many single-ingredient products of the salt
  are listed in each form family (Tablet, Capsule, Syrup, Injection, ...);
* ``search_generic_by_form(keyword, family)``: the listings of one form family,
  so the page can show them when the person picks that form.

* ``add_other_form_samples(...)``: one listing of each missing form family,
  placed after the top three results (their order is unchanged).
"""

import re

from backend.database import execute_query
from backend.services.medicine_service import (
    SEARCH_COLUMNS, _dedupe_search_records, _generic_key, _search_duplicate_key,
    _search_strength_pattern,
)

# Same families, same order of tests, as formFamily() in static/js/app.js.
_FAMILY_RULES = (
    ("inhaler", re.compile(r"inhaler|respule|rotacap|spray|nebul")),
    ("injection", re.compile(r"injection|infusion|vial|syringe|\bpen\b")),
    ("drops", re.compile(r"drop")),
    ("capsule", re.compile(r"capsule|softgel")),
    ("tablet", re.compile(r"tablet|lozenge|pastille")),
    ("liquid", re.compile(r"syrup|suspension|solution|liquid|elixir|linctus|mouthwash|emulsion")),
    ("topical", re.compile(r"cream|gel|ointment|lotion|soap|shampoo|paste|balm|serum|wash")),
    ("powder", re.compile(r"powder|sachet|granule")),
)

FAMILY_LABELS = {
    "tablet": "Tablet",
    "capsule": "Capsule",
    "liquid": "Syrup / suspension",
    "injection": "Injection / infusion",
    "drops": "Drops",
    "topical": "Cream / gel",
    "powder": "Powder / sachet",
    "inhaler": "Inhaler / spray",
}

FORM_RESULT_LIMIT = 40


def form_family(dosage_form):
    text = str(dosage_form or "").lower()
    for family, pattern in _FAMILY_RULES:
        if pattern.search(text):
            return family
    return "other"


def _ingredient_filter(keyword):
    """SQL condition + params selecting single-ingredient products of the
    salt a generic query names, or None when the query is not a salt."""
    ingredient = _generic_key(keyword)
    if not ingredient:
        return None
    strength = _search_strength_pattern(keyword)
    condition = """
        medicines.id IN (
            SELECT i.medicine_id
            FROM medicine_ingredients i
            WHERE i.ingredient_name_norm LIKE ?{strength}
              AND (SELECT COUNT(DISTINCT j.ingredient_name_norm)
                   FROM medicine_ingredients j
                   WHERE j.medicine_id = i.medicine_id) = 1
        )""".format(strength=" AND i.ingredient_strength_norm GLOB ?" if strength else "")
    pattern = f"{ingredient}%"
    params = (pattern, strength) if strength else (pattern,)
    return ingredient, condition, params


def form_overview(keyword):
    """{"ingredient": ..., "forms": [{"family", "label", "count"}, ...]} or None.

    None unless the query names a salt and its listings span two or more form
    families (one family needs no overview)."""
    found = _ingredient_filter(keyword)
    if not found:
        return None
    ingredient, condition, params = found
    # Count distinct products the way the result cards dedupe them, so a chip
    # never promises more listings than the page then shows.
    rows = execute_query(
        f"""SELECT medicine_name, brand_name, strength, dosage_form
            FROM medicines WHERE {condition}""",
        params,
    )
    keys = {}
    for row in rows:
        family = form_family(row["dosage_form"])
        if family != "other":
            keys.setdefault(family, set()).add(_search_duplicate_key(dict(row)))
    counts = {family: len(found) for family, found in keys.items()}
    if len(counts) < 2:
        return None
    forms = [
        {"family": family, "label": FAMILY_LABELS[family], "count": count}
        for family, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return {"ingredient": ingredient, "forms": forms}


def search_generic_by_form(keyword, family, limit=FORM_RESULT_LIMIT):
    """Listings of one form family for a salt query, priced rows first.

    Returns None when the query is not a salt (the caller then keeps the
    normal search)."""
    found = _ingredient_filter(keyword)
    if not found or family not in FAMILY_LABELS:
        return None
    _, condition, params = found
    forms = execute_query(
        f"SELECT DISTINCT dosage_form FROM medicines WHERE {condition}", params,
    )
    wanted = [row["dosage_form"] for row in forms
              if row["dosage_form"] and form_family(row["dosage_form"]) == family]
    if not wanted:
        return []
    placeholders = ",".join("?" for _ in wanted)
    rows = execute_query(
        f"""
        SELECT {SEARCH_COLUMNS}
        FROM medicines
        WHERE {condition} AND dosage_form IN ({placeholders})
        ORDER BY CASE WHEN coalesce(price, 0) > 0 THEN 0 ELSE 1 END,
                 medicine_name COLLATE NOCASE
        """,
        (*params, *wanted),
    )
    return _dedupe_search_records([dict(row) for row in rows])[:limit]


def add_other_form_samples(keyword, rows, overview, after=3, per_family=2, max_samples=6, limit=20):
    """Put one listing of each other form family into a salt search's rows.

    A plain salt search ("diclofenac") returns its best 20 matches, which are
    often all tablets although hundreds of injections exist. For each family in
    `overview` (largest first) that none of `rows` belongs to, one listing of
    that family (priced first) is inserted after the first `after` rows, so the
    top matches keep their order and the first page shows the other forms.
    At most `max_samples` are added. The list is cut back to `limit` rows (the tail of the best matches). Rows are returned unchanged when there
    is no overview or the query asked for a form ("diclofenac injection").
    """
    from backend.services.medicine_service import _requested_forms

    if not overview or not rows or _requested_forms(keyword):
        return rows
    present = {form_family(row.get("dosage_form")) for row in rows}
    seen = {row.get("id") for row in rows}
    samples = []
    for entry in overview.get("forms") or []:
        family = entry.get("family")
        if family in present:
            continue
        taken = 0
        for row in search_generic_by_form(keyword, family) or []:
            if taken >= per_family or len(samples) >= max_samples:
                break
            row = dict(row)
            if row.get("id") not in seen:
                samples.append(row)
                seen.add(row.get("id"))
                taken += 1
    if not samples:
        return rows
    mixed = rows[:after] + samples + rows[after:]
    return mixed[:max(len(rows), limit)]
