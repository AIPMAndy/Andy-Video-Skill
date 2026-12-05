"""Run a private Studio queue in manifest order with per-job results."""
from __future__ import annotations

from pathlib import Path

import studio
from studio_edit import project_asset
from studio_render import render, validate_output_name


def batch(manifest_path: Path):
    manifest_path = manifest_path.expanduser().resolve(strict=True)
    root = manifest_path.parent
    jobs = studio.load(manifest_path).get("jobs")
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("batch manifest must contain a nonempty jobs array")
    identifiers = set()
    for job in jobs:
        if not isinstance(job, dict) or not all(isinstance(job.get(key), str) for key in ("id", "brief", "edit")):
            raise ValueError("each job must have string id, brief and edit fields")
        name = validate_output_name(job["id"]).casefold()
        if name in identifiers:
            raise ValueError("batch job ids must be unique")
        identifiers.add(name)

    results = []
    for job in jobs:
        try:
            brief = project_asset(root, job["brief"], "brief", (".json",))
            report = render(brief, Path(job["edit"]), job["id"])
        except (ValueError, OSError, RuntimeError) as exc:
            report = {"status": "error", "error": str(exc) if isinstance(exc, ValueError) else type(exc).__name__}
        results.append({"id": job["id"], **report})

    delivered = sum(result.get("rendered") is True for result in results)
    return {
        "status": "batch-complete" if delivered == len(results) else "batch-partial",
        "rendered_count": delivered, "failed_count": len(results) - delivered,
        "jobs": results, "release_ready": False, "network_requests": 0, "paid_calls": 0,
    }
