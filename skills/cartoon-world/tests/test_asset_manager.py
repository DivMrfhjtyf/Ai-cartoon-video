import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "asset_library" / "library"))
from asset_manager import AssetLibrary, AssetLibraryError, CatalogValidationError, load_catalog, search_assets, validate_catalog

def sample():
    return {"schema_version": 1, "asset_root": "assets", "assets": [
        {"id":"human_biker_001","name":"Realistic male biker","category":"human",
         "description":"Rigged adult character","style":"realistic","tags":["male","biker","rigged"],
         "status":"available","model_file":"characters/biker.glb","license":{"type":"CC0","verified":True}},
        {"id":"village_night_001","name":"Night village environment","category":"environment",
         "description":"Foggy rural village","style":"realistic","tags":["village","night","fog"],
         "status":"planned","model_file":None,"license":{"type":"TBD","verified":False}}
    ]}

class CatalogTests(unittest.TestCase):
    def test_valid_catalog(self): self.assertEqual(validate_catalog(sample()), [])
    def test_duplicate_ids(self):
        data=sample(); data["assets"].append(dict(data["assets"][0]))
        self.assertTrue(any("duplicates id" in e for e in validate_catalog(data)))
    def test_invalid_category_is_rejected_on_load(self):
        data=sample(); data["assets"][0]["category"]="creature"
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"; path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(CatalogValidationError): load_catalog(path)
    def test_non_object_root(self):
        with self.assertRaises(CatalogValidationError): validate_catalog([])
    def test_search_and_filters(self):
        result=search_assets(sample(),"biker",category="human",tags=["rigged"],status="available")
        self.assertEqual([x["id"] for x in result],["human_biker_001"])
    def test_search_case_insensitive_and_all_terms(self):
        self.assertEqual(len(search_assets(sample(),"REALISTIC BIKER")),1)
        self.assertEqual(search_assets(sample(),"biker temple"),[])

class LocalPathTests(unittest.TestCase):
    def test_missing_available_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); path=root/"catalog"/"assets.json"; path.parent.mkdir()
            path.write_text(json.dumps(sample()),encoding="utf-8")
            missing=AssetLibrary(path).missing_files()
            self.assertEqual(len(missing),1); self.assertEqual(missing[0][0],"human_biker_001")
    def test_existing_file_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); path=root/"catalog"/"assets.json"; path.parent.mkdir()
            model=root/"assets"/"characters"/"biker.glb"; model.parent.mkdir(parents=True); model.write_bytes(b"glTF")
            path.write_text(json.dumps(sample()),encoding="utf-8")
            lib=AssetLibrary(path); self.assertEqual(lib.resolve_asset_path(lib.catalog["assets"][0]),model)
    def test_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); path=root/"catalog"/"assets.json"; path.parent.mkdir()
            data=sample(); data["assets"][0]["model_file"]="../../outside.glb"
            path.write_text(json.dumps(data),encoding="utf-8")
            lib=AssetLibrary(path)
            with self.assertRaises(AssetLibraryError): lib.resolve_asset_path(lib.catalog["assets"][0])
    def test_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"; path.write_text("{",encoding="utf-8")
            with self.assertRaises(CatalogValidationError): load_catalog(path)

if __name__ == "__main__": unittest.main()
