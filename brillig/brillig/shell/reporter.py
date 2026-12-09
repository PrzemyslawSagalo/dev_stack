"""JSON and Markdown report renderers with Two-Stage Provenance."""

from __future__ import annotations

import json
from typing import Any

from brillig.core.models import VerificationReport


def report_to_dict(report: VerificationReport) -> dict[str, Any]:
    """Convert a VerificationReport to a JSON-serializable dictionary."""
    return {
        "overall": report.overall,
        "stages": [
            {
                "stage": stage.stage,
                "name": stage.name,
                "status": stage.status,
                "required": stage.required,
                "details": stage.details,
            }
            for stage in report.stages
        ],
        "provenance": {
            "what": report.provenance.what,
            "why": report.provenance.why,
            "certainty": report.provenance.certainty,
            "blind_spots": list(report.provenance.blind_spots),
        },
    }


def render_json_report(report: VerificationReport) -> str:
    """Render a VerificationReport as formatted JSON."""
    return json.dumps(report_to_dict(report), indent=2)


def render_markdown_report(report: VerificationReport) -> str:
    """Render a VerificationReport as Markdown with a stage table and provenance."""
    lines = [
        f"# Brillig Verification Report: `{report.overall}`",
        "",
        "| Stage | Gate | Verdict | Required | Details |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for stage in report.stages:
        req = "yes" if stage.required else "no"
        details = stage.details.replace("\n", " ").replace("|", "\\|")
        lines.append(f"| `{stage.stage}` | `{stage.name}` | **{stage.status}** | {req} | {details} |")

    lines.extend(
        [
            "",
            "## Two-Stage Provenance",
            "",
            f"- **What:** {report.provenance.what}",
            f"- **Why:** {report.provenance.why}",
            f"- **Certainty:** {report.provenance.certainty}",
            "- **Blind Spots:**",
        ]
    )
    if report.provenance.blind_spots:
        lines.extend(f"  - {spot}" for spot in report.provenance.blind_spots)
    else:
        lines.append("  - None")

    return "\n".join(lines)
