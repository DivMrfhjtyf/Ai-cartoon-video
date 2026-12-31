#!/usr/bin/env python3
"""Search and validate the local 3D asset catalogue."""
import argparse, json, sys
from pathlib import Path
SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "asset_library" / "library"))
from asset_manager import AssetLibrary, AssetLibraryError

def main(argv=None):
    p = argparse.ArgumentParser(description="Search the local realistic 3D asset catalogue.")
    p.add_argument("--catalog", type=Path)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("query", nargs="?", default="")
    s.add_argument("--category", choices=("human","environment","vehicle","camera","animation","outfit"))
    s.add_argument("--tag", action="append", default=[])
    s.add_argument("--status", choices=("planned","available","archived"))
    s.add_argument("--json", action="store_true")
    sub.add_parser("validate")
    a = p.parse_args(argv)
    path = a.catalog or SKILL_DIR / "asset_library" / "catalog" / "assets.json"
    try:
        lib = AssetLibrary(path)
        if a.command == "validate":
            missing = lib.missing_files()
            print(f"Catalogue valid: {len(lib.catalog['assets'])} asset(s).")
            if missing:
                print(f"Missing local files: {len(missing)}")
                for aid, file in missing: print(f"  {aid}: {file}")
            else: print("No missing files among available entries.")
            return 0
        results = lib.search(a.query, category=a.category, tags=a.tag, status=a.status)
        if a.json: print(json.dumps(results, indent=2, ensure_ascii=False))
        elif not results: print("No matching assets.")
        else:
            for x in results:
                print(f"{x['id']} | {x['category']} | {x['status']} | {x['name']} | {x.get('model_file') or '(not assigned)'}")
            print(f"{len(results)} result(s).")
        return 0
    except (AssetLibraryError, OSError) as exc:
        print(f"asset-search: {exc}", file=sys.stderr); return 2

if __name__ == "__main__": raise SystemExit(main())
