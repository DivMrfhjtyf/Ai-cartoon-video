import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from cine import style
from cine.director import is_directed, plan


class DirectorTests(unittest.TestCase):
    def test_script_drives_choices_and_carries_place_over(self):
        p = plan({"script": "A boy walks in the forest at night. He sees a light."})
        a, b = p["shots"]
        self.assertEqual((a["environment"], a["time"], a["camera"]), ("forest", "night", "follow"))
        self.assertEqual((b["environment"], b["time"], b["camera"]), ("forest", "night", "push_in"))
        self.assertEqual(a["particles"], "fireflies")

    def test_json_keys_win_over_keywords(self):
        s = plan({"concept": "rainy ocean", "weather": "clear", "camera": "orbit"})["shots"][0]
        self.assertEqual((s["environment"], s["weather"], s["camera"]), ("ocean", "clear", "orbit"))

    def test_action_follows_text_unless_given(self):
        s = plan({"script": "She waves.", "characters": [{}, {"action": "idle"}]})["shots"][0]
        self.assertEqual([c["action"] for c in s["characters"]], ["wave", "idle"])

    def test_waving_is_not_an_ocean(self):
        s = plan({"script": "At night the girl waves from the river."})["shots"][0]
        self.assertEqual(s["environment"], "river")

    def test_style_order_and_validation(self):
        chars = [{"name": "king"}, {"name": "Ravi", "style": "farmer", "beard": "none"}, {"name": "x", "skin": [1, 0, 0]}]
        king, ravi, x = (c["look"] for c in plan({"concept": "forest", "characters": chars})["shots"][0]["characters"])
        self.assertEqual((king["costume"], king["beard"]), ("royal", "full"))
        self.assertEqual((ravi["costume"], ravi["beard"]), ("dhoti", "none"))
        self.assertEqual(x["skin"], (1, 0, 0))
        for bad in ({"hair": "mohawk"}, {"style": "wizard"}, {"skin": "purple"}):
            with self.assertRaises(ValueError):
                plan({"concept": "x", "characters": [bad]})

    def test_every_shipped_look_resolves(self):
        names = style.load()["looks"]
        plan({"concept": "x", "characters": [{"style": n} for n in names]})

    def test_masks(self):
        s = plan({"concept": "x", "characters": [{"mask": {"type": "spots", "area": "skin"}}],
                  "objects": [{"mask": [{"type": "flakes"}, {"type": "racing_stripe"}]}]})["shots"][0]
        self.assertEqual(s["characters"][0]["masks"][0]["amount"], .4)
        self.assertEqual(len(s["objects"][0]["masks"]), 2)
        with self.assertRaises(ValueError):
            plan({"concept": "x", "characters": [{"mask": {"type": "zebra"}}]})
        with self.assertRaises(ValueError):
            plan({"concept": "x", "render_fps": 60})

    def test_resolution_is_exact_output_height(self):
        p = plan({"concept": "x", "resolution": 200})
        self.assertEqual((p["size"], p["render"]["scale"]), ([356, 200], 1.0))
        self.assertEqual(plan({"concept": "x", "resolution": 300})["size"], [534, 300])

    def test_bad_input_is_rejected(self):
        for sc in ({}, {"concept": "x", "camera": "spin"}, {"concept": "x", "features": {"blom": True}},
                   {"concept": "x", "quality": "ultra"}):
            with self.assertRaises(ValueError):
                plan(sc)

    def test_legacy_and_shipped_examples(self):
        for path in (ROOT / "examples").glob("*.json"):
            sc = json.loads(path.read_text(encoding="utf-8"))
            if is_directed(sc):
                plan(sc)
        self.assertFalse(is_directed({"duration": 6, "drone": "orbit"}))


if __name__ == "__main__":
    unittest.main()
