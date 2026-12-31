"""Standard-library catalogue loader, validator and local asset search."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Iterable

DEFAULT_CATALOG = Path(__file__).resolve().parents[1] / "catalog" / "assets.json"
CATEGORIES = {"human", "environment", "vehicle", "camera", "animation", "outfit"}
STATUSES = {"planned", "available", "archived"}
REQUIRED = {"id", "name", "category", "style", "tags", "status", "license"}

class AssetLibraryError(Exception):
    """Base asset-library error."""

class CatalogValidationError(AssetLibraryError):
    """Invalid catalogue data."""

def validate_catalog(data: Any) -> list[str]:
    if not isinstance(data, dict):
        raise CatalogValidationError("Catalogue root must be a JSON object.")
    errors = []
    if data.get("schema_version") != 1: errors.append("schema_version must be 1.")
    root = data.get("asset_root")
    if not isinstance(root, str) or not root.strip(): errors.append("asset_root must be a non-empty relative directory.")
    elif Path(root).is_absolute(): errors.append("asset_root must be relative.")
    assets = data.get("assets")
    if not isinstance(assets, list):
        errors.append("assets must be a list."); assets = []
    seen = set()
    for i, item in enumerate(assets):
        p = f"assets[{i}]"
        if not isinstance(item, dict):
            errors.append(f"{p} must be an object."); continue
        missing = REQUIRED - item.keys()
        if missing: errors.append(f"{p} missing fields: {', '.join(sorted(missing))}.")
        aid = item.get("id")
        if not isinstance(aid, str): errors.append(f"{p}.id must be a string.")
        elif aid in seen: errors.append(f"{p} duplicates id {aid!r}.")
        else: seen.add(aid)
        if item.get("category") not in CATEGORIES: errors.append(f"{p}.category is invalid.")
        if item.get("status") not in STATUSES: errors.append(f"{p}.status is invalid.")
        if not isinstance(item.get("tags"), list) or not all(isinstance(t, str) for t in item.get("tags", [])):
            errors.append(f"{p}.tags must be a list of strings.")
        lic = item.get("license")
        if not isinstance(lic, dict) or not isinstance(lic.get("type"), str):
            errors.append(f"{p}.license must contain a type string.")
        if item.get("model_file") is not None and not isinstance(item.get("model_file"), str):
            errors.append(f"{p}.model_file must be a string or null.")
    return errors

def load_catalog(path: str | Path = DEFAULT_CATALOG) -> dict[str, Any]:
    path = Path(path).expanduser().resolve()
    try: data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc: raise AssetLibraryError(f"Catalogue not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise CatalogValidationError(f"Invalid JSON in {path}: {exc.msg} (line {exc.lineno})") from exc
    errors = validate_catalog(data)
    if errors: raise CatalogValidationError("Invalid catalogue:\n- " + "\n- ".join(errors))
    return data

def search_assets(catalog: dict[str, Any], query: str = "", *, category: str | None = None,
                  tags: Iterable[str] = (), status: str | None = None) -> list[dict[str, Any]]:
    terms = [x.casefold() for x in query.split() if x]
    wanted = {x.casefold() for x in tags}
    found = []
    for item in catalog.get("assets", []):
        if category and item.get("category") != category: continue
        if status and item.get("status") != status: continue
        item_tags = {str(x).casefold() for x in item.get("tags", [])}
        if wanted and not wanted.issubset(item_tags): continue
        searchable = " ".join(str(item.get(k, "")) for k in ("id", "name", "description", "style")) + " " + " ".join(item_tags)
        if all(term in searchable.casefold() for term in terms): found.append(item)
    return sorted(found, key=lambda x: (x.get("name", "").casefold(), x.get("id", "")))

class AssetLibrary:
    def __init__(self, catalog_path: str | Path = DEFAULT_CATALOG):
        self.catalog_path = Path(catalog_path).expanduser().resolve()
        self.catalog = load_catalog(self.catalog_path)
        self.asset_root = (self.catalog_path.parent.parent / self.catalog["asset_root"]).resolve()

    def search(self, query: str = "", **filters: Any) -> list[dict[str, Any]]:
        return search_assets(self.catalog, query, **filters)

    def resolve_asset_path(self, asset: dict[str, Any]) -> Path | None:
        relative = asset.get("model_file")
        if not relative: return None
        path = (self.asset_root / relative).resolve()
        try: path.relative_to(self.asset_root)
        except ValueError as exc: raise AssetLibraryError(f"Asset path escapes local asset root: {relative}") from exc
        return path

    def missing_files(self) -> list[tuple[str, Path]]:
        missing = []
        for item in self.catalog.get("assets", []):
            if item.get("status") == "available" and item.get("model_file"):
                path = self.resolve_asset_path(item)
                if path and not path.is_file(): missing.append((item["id"], path))
        return missing
