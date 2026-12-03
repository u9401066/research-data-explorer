"""Run the opt-in reader-side audit on one hash-pinned Workbench event archive."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from rde.interface.mcp.resident_denominators import audit_denominator_roles, observations_as_facts


def replay(path, expected_sha256):
    encoded = path.read_bytes()
    archive_sha = sha256(encoded).hexdigest()
    if archive_sha != expected_sha256:
        raise ValueError("ARCHIVE_SHA256_MISMATCH")
    import io

    by_key = {}
    observations = {}
    jobs = set()
    sources = set()
    with ZipFile(io.BytesIO(encoded)) as archive:
        for name in archive.namelist():
            if "/event-" not in name:
                continue
            event = json.loads(archive.read(name))
            key = event["kind"], event["actionId"]
            if key in by_key:
                raise ValueError("DUPLICATE_ARCHIVE_EVENT")
            by_key[key] = (name, event)
            jobs.add(event["jobId"])
            b = event["body"]
            if key[0] == "mcp.request" and b.get("tool") == "resident_exploration":
                sources.add(b["args"]["scope"]["source"])
            if key[0] == "mcp.response" and key[1].startswith("explore/observe/"):
                observation = b.get("data", {})
                if observation.get("status") != "observed":
                    continue
                if (
                    not b.get("bound")
                    or not b.get("observationBound")
                    or observation["action"] in observations
                ):
                    raise ValueError("UNBOUND_OR_DUPLICATE_NATIVE_OBSERVATION")
                observations[observation["action"]] = observation
    if len(jobs) != 1 or len(sources) != 1 or len(observations) != 6:
        raise ValueError("INCOMPLETE_RUN_SCOPE")
    facts = observations_as_facts(observations)
    rows = {}
    counts = Counter()
    for (kind, action), (member, event) in by_key.items():
        body = event["body"]
        if kind != "action.review" or "authorSource" not in body:
            continue
        stage, _, turn, attempt = action.split("/")
        _, delivered = by_key["mcp.response", f"{stage}/review/{turn}/{attempt}"]
        native = delivered["body"]["data"]
        author = body["authorSource"]
        if (
            not body.get("verified")
            or delivered["sha256"] != body["mcpResponse"]
            or sha256(author.encode()).hexdigest() != native["author_source_sha256"]
        ):
            raise ValueError("UNBOUND_AUTHOR_REVIEW")
        result = audit_denominator_roles(author, facts)
        counts["reviews"] += 1
        counts["sentences"] += result["total_sentences"]
        counts["screened_sentences"] += result["screened_sentences"]
        for claim in result["claims"]:
            key = claim["sentence_sha256"]
            item = rows.setdefault(
                key, {k: claim[k] for k in ("quote", "verdict", "code", "locators")}
            )
            item.setdefault("occurrences", []).append(
                {
                    "member": member,
                    "action": action,
                    "event_sha256": event["sha256"],
                    "author_sha256": result["author_sha256"],
                    "sentence": claim["sentence"],
                    "start": claim["start"],
                    "end": claim["end"],
                    "original_disposition": native["status"],
                    "original_issues": native["issues"],
                }
            )
    return {
        "schema": "rde-denominator-shadow-replay-v1",
        "archive_sha256": archive_sha,
        "job": jobs.pop(),
        "source_sha256": sources.pop(),
        "counts": dict(counts),
        "unique_screened": len(rows),
        "sentences": rows,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--archive-sha256", required=True)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    report = (
        json.dumps(replay(args.archive, args.archive_sha256), ensure_ascii=False, indent=2) + "\n"
    )
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as f:
            f.write(report)
    else:
        print(report, end="")
