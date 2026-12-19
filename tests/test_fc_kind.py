import json
import sys
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import fashion_catalog as catalog

SWEATERS = [{"subcategory": "sweaters", "category": "clothes"}] * 16
HITS = [(i, 0.9) for i in range(16)]


def infer(probabilities, use=True, matching_hash=True):
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "query_vector.npy").write_bytes(b"vector")
        digest = sha256(b"vector").hexdigest() if matching_hash else "x"
        evidence = folder / "image_kind.json"
        evidence.write_text(json.dumps({"vector_sha256": digest, "scores": {}, "fc_probs": probabilities}))
        with patch.object(catalog, "TYPE_EVIDENCE_PATH", evidence):
            return catalog.infer_kind(SWEATERS, HITS, use_fashionclip=use)


class FashionClipKindTest(unittest.TestCase):
    def test_confident_prediction_is_used(self):
        self.assertEqual(infer({"cardigan": 0.9, "sweater": 0.1}), "cardigan")

    def test_uncertain_prediction_is_not_forced(self):
        self.assertEqual(infer({"cardigan": 0.5, "sweater": 0.5}), "sweater")  # komşu oylaması geçerli

    def test_old_behaviour_without_the_flag(self):
        self.assertEqual(infer({"cardigan": 0.99}, use=False), "sweater")

    def test_stale_evidence_is_ignored(self):
        self.assertEqual(infer({"cardigan": 0.99}, matching_hash=False), "sweater")


if __name__ == "__main__":
    unittest.main()
