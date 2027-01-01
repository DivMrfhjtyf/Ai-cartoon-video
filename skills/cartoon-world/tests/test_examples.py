import json, unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

class ExampleSceneTests(unittest.TestCase):
    def test_scenes_parse_and_shots_fill_duration(self):
        for path in EXAMPLES.glob("*.json"):
            scene = json.loads(path.read_text(encoding="utf-8"))
            self.assertGreater(scene["duration"], 0, path.name)
            if "shots" in scene:
                self.assertAlmostEqual(sum(s["seconds"] for s in scene["shots"]), scene["duration"], msg=path.name)

if __name__ == "__main__":
    unittest.main()
