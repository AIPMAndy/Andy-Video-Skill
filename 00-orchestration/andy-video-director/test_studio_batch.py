import io
import json
import os
from pathlib import Path
from contextlib import redirect_stdout
import tempfile
import unittest
from unittest.mock import patch

import studio
import studio_batch
from test_studio_edit import fixture, write_edit


class BatchTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.project = self.root / "episode"
        write_edit(self.project, fixture(self.project))
        self.manifest = self.root / "queue.json"

    def queue(self, jobs):
        self.manifest.write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
        return self.manifest

    def test_duplicate_output_id_is_rejected_before_rendering(self):
        job = {"id": "episode-1", "brief": "episode/brief.json", "edit": "edit.json"}
        manifest = self.queue([job, {**job, "id": "EPISODE-1"}])
        with patch.object(studio_batch, "render") as render:
            with self.assertRaisesRegex(ValueError, "unique"):
                studio_batch.batch(manifest)
        render.assert_not_called()

    def test_one_failed_job_does_not_block_next_or_hide_exit_code(self):
        good = {"id": "episode-1", "brief": "episode/brief.json", "edit": "edit.json"}
        manifest = self.queue([
            {**good, "id": "outside", "brief": "../escaped.json"},
            {**good, "id": "bad-edits", "edit": "bad.json"},
            good,
        ])
        stream = io.StringIO()
        with patch.object(studio_batch, "render", side_effect=[
            ValueError("invalid edit"), {"status": "candidate-rendered", "rendered": True},
        ]) as render:
            with redirect_stdout(stream):
                self.assertEqual(studio.main(["batch", "--manifest", str(manifest)]), 2)
        report = json.loads(stream.getvalue())
        self.assertEqual(report["rendered_count"], 1)
        self.assertEqual(report["failed_count"], 2)
        self.assertEqual([job["id"] for job in report["jobs"]], ["outside", "bad-edits", "episode-1"])
        self.assertEqual(render.call_args.args, (self.project / "brief.json", Path("edit.json"), "episode-1"))

    @unittest.skipUnless(os.name == "posix", "POSIX private directory mode")
    def test_new_project_directory_is_owner_only(self):
        self.assertEqual(self.project.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.project / "assets").stat().st_mode & 0o777, 0o700)
