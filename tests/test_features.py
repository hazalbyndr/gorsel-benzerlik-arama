import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import features  # noqa: E402
from query_intent import parse_query  # noqa: E402


def detections(**groups):
    """{grup: değer} -> {grup: {değer: olasılık}}; olasılık yüksek (0.98) verilir."""
    return {group: {value: probability, "other": 1 - probability} for group, (value, probability) in groups.items()}


TEE = {
    "color": ("blue", 0.98), "pattern": ("solid", 0.98), "sleeve": ("short", 0.97), "neckline": ("crew", 0.95),
    "length": ("regular", 0.9),
}


def plan_for(text, kind="t-shirt", source=TEE):
    intent = parse_query(text)
    changes, remainder, free = features.parse_user_changes(intent)
    src = features.source_features(kind, detections(**source), intent.excluded_colors)
    final_kind, final, kept, replaced, dropped = features.merge(kind, src, changes)
    english, turkish = features.build_query(final_kind, final, free)
    return {"changes": changes, "final": final, "replaced": replaced, "dropped": dropped, "tr": turkish, "en": english,
            "kind": final_kind, "remainder": remainder}


class FeatureQueryTest(unittest.TestCase):
    def test_user_change_parsing(self):
        cases = {
            "uzun kollu": {"sleeve": "long"}, "kısa kollu": {"sleeve": "short"}, "kolsuz": {"sleeve": "sleeveless"},
            "çizgili": {"pattern": "striped"}, "kırmızı": {"color": ("red",)}, "bisiklet yaka": {"neckline": "crew"},
            "v yaka": {"neckline": "v"}, "maxi": {"length": "maxi"}, "geniş paça": {"leg": "wide"},
            "topuksuz": {"heel": "flat"}, "kapüşonlu": {"neckline": "hooded"}, "diz boyu": {"shaft": "knee"},
        }
        for text, expected in cases.items():
            changes, remainder, _ = features.parse_user_changes(parse_query(text))
            self.assertEqual(changes, expected, text)
            self.assertEqual(remainder, "", text)

    def test_only_requested_feature_changes(self):
        sleeve = plan_for("uzun kollu")
        self.assertEqual(sleeve["tr"], "mavi uzun kollu bisiklet yaka tişört")
        self.assertEqual(sleeve["replaced"], {"sleeve": "short"})
        striped = plan_for("çizgili")
        self.assertEqual(striped["tr"], "mavi çizgili kısa kollu bisiklet yaka tişört")
        red = plan_for("kırmızı")
        self.assertEqual(red["tr"], "kırmızı kısa kollu bisiklet yaka tişört")
        self.assertEqual(red["replaced"], {"color": "blue"})

    def test_several_features_all_update(self):
        plan = plan_for("kırmızı çizgili uzun kollu")
        self.assertEqual(plan["tr"], "kırmızı çizgili uzun kollu bisiklet yaka tişört")
        self.assertEqual(plan["en"], "red striped long sleeve crew neck t-shirt")

    def test_unreliable_source_features_are_not_invented(self):
        # düz desen (kesinlik düşük) ve v yaka güvenilir sayılmaz: sorguya girmez
        plan = plan_for("uzun kollu", source={"color": ("blue", 0.98), "pattern": ("solid", 0.99), "neckline": ("v", 0.99)})
        self.assertEqual(plan["tr"], "mavi uzun kollu tişört")
        # renk belirsizse eklenmez
        unsure = plan_for("uzun kollu", source={"color": ("blue", 0.55), "sleeve": ("short", 0.97)})
        self.assertEqual(unsure["tr"], "uzun kollu tişört")
        # kalıp grubu güvenilir değil: kaynaktan alınmaz, ama kullanıcı yazarsa sorguya girer
        self.assertEqual(plan_for("bol", source={"color": ("blue", 0.98), "fit": ("fitted", 0.99)})["tr"], "mavi bol kesim tişört")

    def test_user_kind_drops_inapplicable_features(self):
        trousers = plan_for("pantolon")
        self.assertEqual(trousers["tr"], "mavi pantolon")  # kol ve yaka pantolonda anlamsız
        self.assertNotIn("sleeve", trousers["final"])
        sweater = plan_for("kazak")
        self.assertEqual(sweater["tr"], "mavi kısa kollu bisiklet yaka kazak")

    def test_unsuitable_request_is_dropped(self):
        plan = plan_for("topuklu")  # tişörtte topuk anlamsız
        self.assertEqual(plan["dropped"], ["heel"])
        self.assertNotIn("topuklu", plan["tr"])

    def test_heel_change_adjusts_shoe_kind(self):
        shoe = {"color": ("black", 0.95)}
        self.assertEqual(plan_for("topuksuz", "heels", shoe)["kind"], "flats")
        self.assertEqual(plan_for("topuklu", "flats", shoe)["kind"], "heels")
        self.assertEqual(plan_for("topuksuz", "boots", shoe)["kind"], "boots")

    def test_excluded_color_is_not_kept(self):
        plan = plan_for("mavi olmayan")
        self.assertNotIn("blue", plan["final"].get("color", ()))

    def test_unrecognized_words_stay_in_remainder(self):
        self.assertEqual(plan_for("deri ceket")["kind"], "jacket")
        self.assertEqual(plan_for("pamuklu")["remainder"], "pamuklu")


class FeatureTableTest(unittest.TestCase):
    def test_vocabulary_is_consistent(self):
        for group, values in features.VOCABULARY.items():
            self.assertEqual(features.TABLE_VALUES[group], tuple(values))
            for value, (english, turkish, kinds) in values.items():
                self.assertTrue(english and turkish and kinds, (group, value))
        self.assertEqual(features.values_for("sleeve", "trousers"), [])
        self.assertEqual(features.values_for("length", "skirt"), ["mini", "midi", "maxi"])


if __name__ == "__main__":
    unittest.main()
