"""Private offline experiment loader. Never imported by the public app."""
import json
from pathlib import Path

from data_pipeline import SCHEMA_VERSION, SPLITS, digest, canonical, validate_rights


def load_bundle(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    raw = (directory / "recipes.json").read_bytes()
    if manifest.get("schema_version") != SCHEMA_VERSION or manifest.get("corpus_sha256") != digest(raw):
        raise ValueError("Corpus version or checksum mismatch.")
    hashes = manifest.get("input_sha256")
    if not isinstance(hashes, dict) or set(hashes) != set(SPLITS):
        raise ValueError("Missing split provenance.")
    validate_rights(manifest.get("rights"), hashes)
    if (manifest.get("usage") != "private_offline_only"
            or manifest.get("public_display") is not False
            or manifest.get("external_generation") is not False):
        raise ValueError("Private bundles must prohibit public display and external generation.")
    payload = json.loads(raw)
    if payload.get("schema_version") != SCHEMA_VERSION or not isinstance(payload.get("records"), list):
        raise ValueError("Invalid corpus schema.")
    records = payload["records"]
    if manifest.get("records") != len(records):
        raise ValueError("Corpus count mismatch.")
    seen = set()
    ids = set()
    for item in records:
        if not isinstance(item, dict) or item.get("split") != "train":
            raise ValueError("Only training recipes are eligible.")
        for key, maximum in (("title", 240), ("ingredients", 32000), ("steps", 32000)):
            if not isinstance(item.get(key), str) or not item[key].strip() or len(item[key]) > maximum:
                raise ValueError("Missing or oversized recipe text.")
        if item.get("course") not in (None, "Starter", "Main", "Dessert"):
            raise ValueError("Unrecognized explicit course.")
        title = canonical(item["title"])
        rid = item.get("recipe_id")
        if not title or title in seen or not isinstance(rid, str) or rid in ids:
            raise ValueError("Missing identity or duplicate recipe.")
        seen.add(title)
        ids.add(rid)
    return records, manifest
