"""What the paid jobs cost, from their receipts. Run: uv run tools/test_cost.py"""
# /// script
# requires-python = ">=3.10"
# ///
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import cost  # noqa: E402

PRO = "fal-ai/nano-banana-pro/edit"


class Cost(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.main = Path(tmp.name) / "game" / ".gk"
        self.tree = Path(tmp.name) / "game.wt" / "162-door" / ".gk"

    def job(self, folder: Path, request: str, endpoint: str = PRO, result: dict | None = None, at: str = "2026-03-22T10:00:00+00:00", **given) -> None:
        folder.mkdir(parents=True)
        (folder / "job.json").write_text(json.dumps({"endpoint_id": endpoint, "request_id": request, "created_at": at, "input": given,
                                                     "status_url": "https://signed.invalid/secret"}), encoding="utf-8")
        if result is not None:
            (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")

    def read(self) -> cost.Count:
        return cost.read([self.main, self.tree])

    def total(self) -> float:
        return round(sum(cost.dollars(j)[0] or 0 for j in self.read().jobs), 4)

    def test_a_copy_counts_once_and_the_one_with_a_result_wins(self) -> None:
        self.job(self.main / "jobs/fal/door", "a")
        self.job(self.tree / "jobs/fal/door", "a", result={"images": [{}]})
        count = self.read()
        self.assertEqual((len(count.jobs), len(count.unfinished), count.copies), (1, 0, 1))
        self.assertEqual(count.jobs[0].ticket, "#162")

    def test_every_picture_of_a_job_costs(self) -> None:
        self.job(self.main / "jobs/fal/two", "a", result={"images": [{}, {}]}, resolution="2K")
        self.assertEqual(self.total(), 0.30)

    def test_the_bill_goes_before_the_price_list(self) -> None:
        self.job(self.main / "jobs/fal/x", "a", "google/nano-banana-3/edit", {"images": [{}], "usage": {"cost": 0.0588}}, resolution="1K")
        self.assertEqual(self.total(), 0.0588)

    def test_small_and_large_k(self) -> None:
        self.job(self.main / "jobs/fal/x", "a", "blackforestlabs/flux-3.1/edit-image", {"images": [{}]}, resolution="1k")
        self.assertEqual(self.total(), 0.03)

    def test_by_length(self) -> None:
        self.job(self.main / "jobs/fal/say", "a", "fal-ai/elevenlabs/tts/eleven-v3", {"audio": {}}, text="x" * 500)
        self.job(self.main / "jobs/fal/clip", "b", "fal-ai/kling-video/v3/standard/image-to-video", {"video": {}}, duration="5", generate_audio=False)
        self.job(self.main / "jobs/fal/hit", "c", "mirelo-ai/sfx2.1/text-to-audio/mono", {"audio": []}, duration=4, num_samples=2)
        self.assertEqual(self.total(), round(0.05 + 0.42 + 0.12, 4))

    def test_no_result_or_an_error_is_not_in_the_sum(self) -> None:
        self.job(self.main / "jobs/fal/x", "a")
        self.job(self.main / "jobs/fal/y", "b", result={"error": "no"})
        self.assertEqual(self.total(), 0)
        self.assertIn("2 jobs without a saved result", cost.report(self.read()))

    def test_what_has_no_price_is_said(self) -> None:
        self.job(self.main / "jobs/fal/x", "a", "new/model", {"images": [{}]})
        own = self.main / "jobs/tripo/bed"
        own.mkdir(parents=True)
        (own / "job.json").write_text('{"task_id": "t", "request": {"model": "v3.1"}, "image": "x"}', encoding="utf-8")
        face = self.main / "jobs/tripo/face"
        face.mkdir()
        (face / "job.json").write_text('{"task_id": "f", "request": {"model": "banana_pro"}, "image": "x"}', encoding="utf-8")
        said = cost.report(self.read())
        self.assertIn("Pictures: 1 in 1 jobs, 0.00 dollars (1 jobs without a price)", said)
        self.assertIn("1 jobs of new/model: not in the price list", said)
        self.assertIn("1 jobs of Tripo's own API, 3D models", said)

    def test_a_broken_receipt_is_named_and_nothing_private_is_printed(self) -> None:
        self.job(self.main / "jobs/fal/x", "a", result={"images": [{"url": "https://signed.invalid/p"}]}, prompt="secret words")
        (self.main / "jobs/broken").mkdir()
        (self.main / "jobs/broken/job.json").write_text("{", encoding="utf-8")
        said = cost.report(self.read())
        self.assertIn("JSONDecodeError", said)
        self.assertNotIn("signed", said)
        self.assertNotIn("secret", said)

    def test_weeks_start_on_monday(self) -> None:
        self.job(self.main / "jobs/fal/x", "a", result={"images": [{}]}, at="2026-03-24T12:00:00+00:00")
        self.assertEqual(cost.week_of(self.read().jobs[0]), "2026-03-23")

    def test_ticket_from_the_folder(self) -> None:
        for path, ticket in {"jobs/fal/snd309d/ear-a": "#309", "art/51/jobs/m-marks2": "#51", "art-16-harbour/jobs/bed": "#16",
                             "kept/150-jobs/fal/letter": "#150", "kept/voices/124-people-voices/fal/people/boy/design-a-11": "#124",
                             "jobs/fal/boss-v3-board-end/job": "no ticket: boss", "jobs/fal/door-r9-head1": "no ticket: door"}.items():
            self.assertEqual(cost.ticket_of(self.main / path, self.main), ticket, path)
        self.assertEqual(cost.ticket_of(self.tree / "114/ways/a", self.tree), "#114")
        self.assertEqual(cost.ticket_of(self.tree / "jobs/fal/door", self.tree), "#162")


if __name__ == "__main__":
    unittest.main()
