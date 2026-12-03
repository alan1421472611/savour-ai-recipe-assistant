"""Offline CSV audit and rights-gated, train-only recipe corpus builder.

No network, pandas, model, or secrets dependency. Raw text never appears in audits.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import statistics
import unicodedata
from collections import Counter
from pathlib import Path

SCHEMA_VERSION = 1
SPLITS = ("train", "dev", "test")
FIELDS = ("Title", "Ingredients", "Recipe")
LICENSES = {"CC0-1.0", "CC-BY-4.0", "CC-BY-3.0"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def canonical(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def normalized_text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty_or_non_string")
    if any(unicodedata.category(c) == "Cc" and c not in "\n\r\t" for c in value):
        raise ValueError("control_characters")
    return " ".join(unicodedata.normalize("NFKC", value).split())


def parse_list(value):
    if not isinstance(value, str) or len(value) > 32000:
        raise ValueError("invalid_list_size")
    try:
        parsed = json.loads(value)
    except (ValueError, TypeError):
        raise ValueError("invalid_json") from None
    if not isinstance(parsed, list) or not 1 <= len(parsed) <= 200:
        raise ValueError("empty_or_non_list")
    return [normalized_text(item) for item in parsed]


def normalize_row(row):
    if None in row or any(row.get(field) is None for field in FIELDS):
        raise ValueError("ragged_row")
    title = normalized_text(row["Title"])
    if len(title) > 240 or not canonical(title):
        raise ValueError("invalid_title")
    try:
        ingredients = parse_list(row["Ingredients"])
    except ValueError as exc:
        raise ValueError("Ingredients:" + str(exc)) from None
    try:
        steps = parse_list(row["Recipe"])
    except ValueError as exc:
        raise ValueError("Recipe:" + str(exc)) from None
    return {
        "title": title, "ingredients": " ; ".join(ingredients),
        "steps": " ".join(steps), "course": None,
        "ingredient_count": len(ingredients), "step_count": len(steps),
    }


def identity_keys(recipe):
    title = canonical(recipe["title"])
    body = canonical(recipe["ingredients"]) + "\n" + canonical(recipe["steps"])
    return {"title": title, "body": digest(body.encode()),
            "content": digest((title + "\n" + body).encode())}


def scan_split(path):
    """Count all logical CSV records; validate JSON arrays without evaluating code."""
    path = Path(path)
    raw = path.read_bytes()
    report = {"filename": path.name, "bytes": len(raw), "sha256": digest(raw)}
    snapshot = io.StringIO(raw.decode("utf-8-sig"), newline="")
    del raw
    errors = Counter()
    nulls = Counter()
    counters = {key: Counter() for key in ("content", "title", "body")}
    lengths = {key: [] for key in ("title_chars", "ingredient_count", "step_count", "steps_chars")}
    recipes = []
    rows = 0
    with snapshot as handle:
        reader = csv.DictReader(handle, strict=True)
        report["columns"] = reader.fieldnames
        if reader.fieldnames != list(FIELDS):
            raise ValueError(f"{path.name}: expected exact columns {FIELDS}")
        for rows, row in enumerate(reader, start=1):
            for field in FIELDS:
                if not row.get(field, "") or not row[field].strip():
                    nulls[field] += 1
            # Also quarantine matching titles from invalid held-out records.
            raw_title = canonical(str(row.get("Title") or ""))
            try:
                recipe = normalize_row(row)
            except ValueError as exc:
                errors[str(exc)] += 1
                if raw_title:
                    counters["title"][raw_title] += 1
                continue
            recipe["source_row"] = rows
            recipes.append(recipe)
            for key, value in identity_keys(recipe).items():
                counters[key][value] += 1
            lengths["title_chars"].append(len(recipe["title"]))
            lengths["steps_chars"].append(len(recipe["steps"]))
            lengths["ingredient_count"].append(recipe["ingredient_count"])
            lengths["step_count"].append(recipe["step_count"])
    report.update({
        "rows": rows, "valid_rows": len(recipes), "invalid_rows": rows - len(recipes),
        "missing_fields": {field: nulls[field] for field in FIELDS},
        "rejection_reasons": dict(sorted(errors.items())),
        "duplicates": {key: sum(count - 1 for count in counts.values())
                       for key, counts in counters.items()},
        "unique": {key: len(counts) for key, counts in counters.items()},
        "lengths": {key: {"min": min(values), "median": statistics.median(values), "max": max(values)}
                    for key, values in lengths.items() if values},
    })
    return report, recipes, counters


def inspect(paths):
    if set(paths) != set(SPLITS):
        raise ValueError("All three splits are required, including held-out exclusion checks.")
    resolved = [Path(paths[split]).resolve() for split in SPLITS]
    if len(set(resolved)) != 3:
        raise ValueError("Each split must be a different file.")
    reports, records, keys = {}, {}, {}
    for split in SPLITS:
        reports[split], records[split], keys[split] = scan_split(paths[split])
    if len({reports[split]["sha256"] for split in SPLITS}) != 3:
        raise ValueError("Split contents must differ; duplicate input files were supplied.")
    overlaps = {}
    for left, right in (("train", "dev"), ("train", "test"), ("dev", "test")):
        overlaps[f"{left}_{right}"] = {
            key: len(keys[left][key].keys() & keys[right][key].keys())
            for key in ("content", "title", "body")
        }
    heldout = {key: keys["dev"][key].keys() | keys["test"][key].keys()
               for key in ("content", "title", "body")}
    selected = []
    seen = {key: set() for key in heldout}
    removed = Counter()
    for recipe in records["train"]:
        identities = identity_keys(recipe)
        if any(value in heldout[key] for key, value in identities.items()):
            removed["heldout_overlap"] += 1
        elif any(value in seen[key] for key, value in identities.items()):
            removed["within_train_duplicate"] += 1
        else:
            selected.append(recipe)
            for key, value in identities.items():
                seen[key].add(value)
    return {
        "schema_version": SCHEMA_VERSION, "splits": reports, "overlaps_unique_keys": overlaps,
        "selection": {"eligible_train_rows": len(selected), "excluded": dict(removed)},
        "missing_metadata": ["course", "source_url", "license", "recipe_id", "nutrition", "allergens"],
        "evaluation": "No metrics computed. Legacy golden queries are development regression checks only.",
        "limitations": ["Same-title/body exclusion is conservative, not semantic near-duplicate detection.",
                        "No source identity, stable IDs, course labels or license can be recovered from these fields.",
                        "dev/test content must never enter retrieval, prompts, labels or tuning."],
    }, selected


def validate_rights(rights, hashes):
    """Require a reviewed license record bound to the exact input files.

    This verifies a review record's completeness, not the truth of a legal claim.
    The maintainer must inspect the source terms before supplying that record.
    """
    if not isinstance(rights, dict):
        raise ValueError("Missing rights review; audit is allowed but corpus import is blocked.")
    if rights.get("license") not in LICENSES or rights.get("redistribution_permitted") is not True:
        raise ValueError("No supported redistribution license has been reviewed.")
    for key in ("source_url", "license_url", "attribution", "reviewed_by", "reviewed_on", "evidence"):
        if not isinstance(rights.get(key), str) or not rights[key].strip():
            raise ValueError(f"Rights record missing {key}.")
    if not all(rights[key].startswith("https://") for key in ("source_url", "license_url")):
        raise ValueError("Source and license URLs must use https.")
    if rights.get("input_sha256") != hashes:
        raise ValueError("Rights review does not match the three input hashes.")


def private_output_path(output):
    """Keep private reports/bundles outside the app tree and any Git checkout."""
    output = Path(output).resolve()
    app_root = Path(__file__).resolve().parent
    if output == app_root or app_root in output.parents:
        raise ValueError("Private output must be outside the public app/repository.")
    if any((parent / ".git").exists() for parent in (output, *output.parents)):
        raise ValueError("Private output cannot be placed in a Git checkout.")
    return output


def build_bundle(report, recipes, rights, output):
    hashes = {split: report["splits"][split]["sha256"] for split in SPLITS}
    validate_rights(rights, hashes)
    # Exclude overlap with the shipped curated corpus too, to preserve unique titles.
    from recipe_logic import CURATED_RECIPES
    curated = {canonical(recipe["title"]) for recipe in CURATED_RECIPES}
    records = []
    for recipe in recipes:
        if canonical(recipe["title"]) in curated:
            continue
        record = {key: recipe[key] for key in ("title", "ingredients", "steps", "course", "source_row")}
        record.update({"recipe_id": identity_keys(recipe)["content"], "split": "train"})
        records.append(record)
    payload = {"schema_version": SCHEMA_VERSION, "records": records}
    data = json_bytes(payload)
    manifest = {
        "schema_version": SCHEMA_VERSION, "records": len(records),
        "corpus_sha256": digest(data), "input_sha256": hashes, "rights": rights,
        "usage": "private_offline_only", "public_display": False, "external_generation": False,
        "policy": "train-only; heldout title/body/content exclusion; no inferred courses",
    }
    output = private_output_path(output)
    if output.exists():
        raise ValueError("Output already exists; use a new versioned directory.")
    output.mkdir(parents=True)
    (output / "recipes.json").write_bytes(data)
    (output / "manifest.json").write_bytes(json_bytes(manifest))
    (output / "ATTRIBUTION.txt").write_text(rights["attribution"] + "\n" + rights["license_url"] + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("audit", "build"))
    for split in SPLITS:
        parser.add_argument(f"--{split}", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--rights", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report, recipes = inspect({split: getattr(args, split) for split in SPLITS})
        rights = json.loads(args.rights.read_text(encoding="utf-8")) if args.rights else None
        report["import_status"] = "blocked_pending_rights_review"
        if args.command == "build":
            if not args.output:
                raise ValueError("build requires --output")
            manifest = build_bundle(report, recipes, rights, args.output)
            report.update(import_status="built", built_records=manifest["records"])
        report_path = private_output_path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_bytes(json_bytes(report))
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"Data pipeline refused the request: {exc}\n")


if __name__ == "__main__":
    main()
