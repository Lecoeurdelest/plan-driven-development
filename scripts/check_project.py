#!/usr/bin/env python3
"""Validate project structure, task status, preservation, and evidence metadata."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys


RISKS = {"standard", "critical"}
PRESERVATION_DISPOSITIONS = {"preserve", "enhance", "supersede", "remove"}
PROTECTED_CHANGES = {"remove", "semantic_change", "authority_change"}
TASK_STATUS_MARKERS = {
    "todo": "[]",
    "ready": "[]",
    "in_progress": "[!]",
    "verifying": "[!]",
    "blocked": "[!]",
    "needs_revalidation": "[!]",
    "done": "[x]",
}
TASK_RELEVANCE = {"current", "superseded", "retired"}
COMPLETION_BASES = {"evidence", "calibrated"}
EXECUTED_METHODS = {"behavioral_test", "device_observation"}
METHODS = EXECUTED_METHODS | {"static_flow", "manual_review", "document_check"}
AGENT_CANONICAL = "AGENTS.md"
AGENT_CANONICAL_LEGACY = ".agent/AGENTS.md"
AGENT_SIZE_LIMIT = 32 * 1024
IMPORTING_ADAPTERS = {"CLAUDE.md", "GEMINI.md"}
AGENT_INDEX = ".agent/index.json"
ADAPTER_KINDS = {"file", "symlink"}
GENERATED_REGION = re.compile(
    r"<!--\s*pdd:generated:begin\s+id=(?P<id>[^\s>]+)(?P<attrs>[^>]*?)-->"
    r"(?P<body>.*?)"
    r"<!--\s*pdd:generated:end\s+id=(?P=id)\s*-->",
    re.DOTALL,
)
TASK_ID = re.compile(r"\b[A-Za-z][A-Za-z0-9_.]*-[A-Za-z0-9][A-Za-z0-9_.-]*\b")
SHA256 = re.compile(r"[0-9a-f]{64}")


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def score(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1


def strings(value):
    return isinstance(value, list) and all(nonempty(item) for item in value)


def load(path):
    raw = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() == ".json":
        return json.loads(raw)
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("YAML requires PyYAML; alternatively use JSON.") from exc
    try:
        return yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML: {exc}") from exc


def validate_preservation(model, errors, used_ids):
    preservation = model.get("preservation")
    if preservation is None:
        return
    if not isinstance(preservation, dict):
        errors.append("preservation must be an object.")
        return

    baselines = preservation.get("baselines")
    if not isinstance(baselines, list) or not baselines:
        errors.append("preservation.baselines must be a nonempty list.")
    else:
        for baseline in baselines:
            if not isinstance(baseline, dict) or not all(nonempty(baseline.get(k)) for k in ("id", "source", "revision")):
                errors.append("Every preservation baseline requires id, source, and revision.")
                continue
            identifier = baseline["id"]
            if identifier in used_ids:
                errors.append(f"Duplicate id: {identifier}.")
            used_ids.add(identifier)

    artifacts = preservation.get("artifacts")
    artifact_ids, replacement_refs = set(), []
    if not isinstance(artifacts, list) or not artifacts:
        errors.append("preservation.artifacts must be a nonempty list.")
    else:
        for artifact in artifacts:
            if not isinstance(artifact, dict) or not all(nonempty(artifact.get(k)) for k in ("id", "path", "role")):
                errors.append("Every preserved artifact requires id, path, and role.")
                continue
            identifier = artifact["id"]
            if identifier in used_ids:
                errors.append(f"Duplicate id: {identifier}.")
            used_ids.add(identifier)
            artifact_ids.add(identifier)
            path = Path(artifact["path"])
            if path.is_absolute() or ".." in path.parts:
                errors.append(f"{identifier}: preserved artifact path must stay within the project root.")
            disposition = artifact.get("disposition")
            if disposition not in PRESERVATION_DISPOSITIONS:
                errors.append(f"{identifier}: invalid preservation disposition.")
            if disposition in {"supersede", "remove"} and not nonempty(artifact.get("approval")):
                errors.append(f"{identifier}: {disposition} requires explicit approval.")
            if disposition == "supersede" and (not strings(artifact.get("replacement_ids")) or not artifact["replacement_ids"]):
                errors.append(f"{identifier}: supersede requires replacement_ids.")
            elif disposition == "supersede":
                replacement_refs.append((identifier, artifact["replacement_ids"]))

    for identifier, replacement_ids in replacement_refs:
        for replacement_id in replacement_ids:
            if replacement_id not in artifact_ids:
                errors.append(f"{identifier}: unknown replacement artifact {replacement_id}.")

    conventions = preservation.get("conventions")
    if not strings(conventions) or not conventions or len(set(conventions)) != len(conventions):
        errors.append("preservation.conventions must be unique nonempty strings.")
    dimensions = preservation.get("status_dimensions")
    if not strings(dimensions) or not {"execution", "relevance"}.issubset(set(dimensions)):
        errors.append("preservation.status_dimensions must include execution and relevance.")
    approvals = preservation.get("approval_required_for")
    if not strings(approvals) or not PROTECTED_CHANGES.issubset(set(approvals)):
        errors.append("preservation.approval_required_for must protect removal, semantic, and authority changes.")


def completion_policy(policy):
    declared = policy.get("completion_policy")
    if declared is None:
        legacy = policy.get("calibration_required_for_auto_advance") is True
        return dict.fromkeys(RISKS, "calibrated" if legacy else "evidence")
    return declared


def validate_verification(policy, errors):
    if not isinstance(policy, dict):
        errors.append("verification policy is required.")
        return
    flag = policy.get("calibration_required_for_auto_advance")
    if flag is not None and not isinstance(flag, bool):
        errors.append("calibration_required_for_auto_advance must be a boolean when present.")
    bases = completion_policy(policy)
    if not isinstance(bases, dict) or set(bases) != RISKS or not all(
            isinstance(basis, str) and basis in COMPLETION_BASES for basis in bases.values()):
        errors.append("completion_policy must map standard and critical to evidence or calibrated.")
        return
    if flag is True and "evidence" in bases.values():
        errors.append("calibration_required_for_auto_advance contradicts an evidence completion_policy.")
    thresholds = policy.get("thresholds")
    if thresholds is None and "calibrated" not in bases.values():
        return
    if not isinstance(thresholds, dict) or not all(score(thresholds.get(k)) for k in RISKS):
        errors.append("thresholds must contain finite standard/critical scores in [0,1].")
    elif thresholds["critical"] < thresholds["standard"]:
        errors.append("Critical threshold cannot be below standard threshold.")


def validate_stored_data(policy, requirements, errors, warnings):
    declared = policy.get("stored_data") if isinstance(policy, dict) else None
    if declared is None:
        warnings.append("verification.stored_data is missing: name the critical requirement, with its own task, that protects data the program cannot rebuild, at the latest with the next change to how that data is written, migrated, or deleted; write none only if the program keeps no such data.")
    elif declared != "none" and (not isinstance(declared, str) or requirements.get(declared, {}).get("risk") != "critical"):
        errors.append("verification.stored_data must be none or the id of a critical requirement.")


def validate_model(model):
    errors, warnings = [], []
    if not isinstance(model, dict):
        return ["Model must be an object."], warnings
    if type(model.get("schema_version")) is not int or model["schema_version"] != 1:
        errors.append("schema_version must be integer 1.")
    project = model.get("project")
    if not isinstance(project, dict) or not all(nonempty(project.get(k)) for k in ("id", "plan_file")):
        errors.append("project requires id and plan_file.")

    indexes, used_ids = {}, set()
    for kind in ("components", "decisions", "requirements", "tasks"):
        items = model.get(kind)
        indexes[kind] = {}
        if not isinstance(items, list):
            errors.append(f"{kind} must be a list.")
            continue
        if kind in ("requirements", "tasks") and not items:
            errors.append(f"{kind} cannot be empty.")
        for item in items:
            if not isinstance(item, dict) or not nonempty(item.get("id")):
                errors.append(f"Every {kind} entry needs an id.")
                continue
            identifier = item["id"]
            if identifier in used_ids:
                errors.append(f"Duplicate id: {identifier}.")
            used_ids.add(identifier)
            indexes[kind][identifier] = item
            if not nonempty(item.get("title")):
                errors.append(f"{identifier}: title is required.")

    validate_preservation(model, errors, used_ids)

    for identifier, decision in indexes["decisions"].items():
        if not isinstance(decision.get("status"), str) or decision["status"] not in {"proposed", "accepted", "rejected", "superseded"}:
            errors.append(f"{identifier}: invalid decision status.")

    criteria = {}
    for identifier, requirement in indexes["requirements"].items():
        if not isinstance(requirement.get("risk"), str) or requirement["risk"] not in RISKS:
            errors.append(f"{identifier}: risk must be standard or critical.")
        source = requirement.get("source")
        if not isinstance(source, dict) or not all(nonempty(source.get(k)) for k in ("file", "section")):
            errors.append(f"{identifier}: source file and section are required.")
        acceptance = requirement.get("acceptance")
        if not isinstance(acceptance, list) or not acceptance:
            errors.append(f"{identifier}: acceptance criteria are required.")
            continue
        for criterion in acceptance:
            if not isinstance(criterion, dict) or not nonempty(criterion.get("id")):
                errors.append(f"{identifier}: criterion needs an id.")
                continue
            cid = criterion["id"]
            if cid in used_ids:
                errors.append(f"Duplicate id: {cid}.")
            used_ids.add(cid)
            criteria[cid] = identifier
            if not nonempty(criterion.get("statement")):
                errors.append(f"{cid}: statement is required.")
            methods = criterion.get("verification")
            if not strings(methods) or not methods or len(set(methods)) != len(methods):
                errors.append(f"{cid}: verification needs unique nonempty method names.")
            elif not set(methods) <= METHODS:
                warnings.append(f"{cid}: unknown verification method {sorted(set(methods) - METHODS)}.")

    graph, mapped = {}, set()
    for identifier, task in indexes["tasks"].items():
        for field, target in (("requirement_ids", "requirements"), ("component_ids", "components"),
                              ("decision_ids", "decisions"), ("depends_on", "tasks"), ("acceptance_ids", None)):
            values = task.get(field)
            if not strings(values):
                errors.append(f"{identifier}: {field} must be a list of strings.")
                continue
            if len(values) != len(set(values)):
                errors.append(f"{identifier}: duplicate {field} references.")
            if field in {"requirement_ids", "acceptance_ids"} and not values:
                errors.append(f"{identifier}: {field} cannot be empty.")
            available = criteria if target is None else indexes[target]
            for value in values:
                if value not in available:
                    errors.append(f"{identifier}: unknown {field} reference {value}.")
            if field == "requirement_ids":
                mapped.update(values)
            if field == "depends_on":
                graph[identifier] = [v for v in values if v in available]
        requirement_ids = task.get("requirement_ids", [])
        if strings(task.get("acceptance_ids")) and strings(requirement_ids):
            for cid in task["acceptance_ids"]:
                if cid in criteria and criteria[cid] not in requirement_ids:
                    errors.append(f"{identifier}: {cid} belongs to an unreferenced requirement.")
        if strings(task.get("decision_ids")):
            for did in task["decision_ids"]:
                if did in indexes["decisions"] and indexes["decisions"][did].get("status") != "accepted":
                    warnings.append(f"{identifier}: decision {did} is not accepted.")

    remaining = {key: set(values) for key, values in graph.items()}
    while remaining:
        ready = {key for key, deps in remaining.items() if not deps}
        if not ready:
            errors.append("Dependency cycle involving: " + ", ".join(sorted(remaining)))
            break
        remaining = {key: deps - ready for key, deps in remaining.items() if key not in ready}

    for identifier in sorted(set(indexes["requirements"]) - mapped):
        warnings.append(f"{identifier}: no task mapping; confirm explicit deferral or ownership.")

    validate_verification(model.get("verification"), errors)
    validate_stored_data(model.get("verification"), indexes["requirements"], errors, warnings)
    return errors, warnings


def markdown_cells(line):
    line = line.strip()
    if not line.startswith("|") or not line.endswith("|"):
        return None
    return [cell.strip() for cell in line[1:-1].split("|")]


def plain_cell(cell):
    return cell.replace("`", "").replace("*", "").strip()


def meaningful_cell(cell):
    value = plain_cell(cell).lower()
    return bool(value) and value not in {"-", "—", "n/a", "none", "pending"} and not (
        value.startswith("<") and value.endswith(">")
    )


def audit_task_status_index(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    errors, warnings, checked = [], [], []
    required = {"status", "id", "execution", "relevance", "detail", "evidence"}
    table_found, seen = False, set()
    index = 0
    while index < len(lines):
        header = markdown_cells(lines[index])
        if not header:
            index += 1
            continue
        names = [plain_cell(cell).lower() for cell in header]
        if "status" not in names or "id" not in names:
            index += 1
            continue
        table_found = True
        missing = sorted(required - set(names))
        if missing:
            errors.append("Task status table is missing columns: " + ", ".join(missing) + ".")
            index += 1
            continue
        columns = {name: names.index(name) for name in required}
        index += 1
        separator = markdown_cells(lines[index]) if index < len(lines) else None
        if not separator or len(separator) != len(header) or not all(
                re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in separator):
            errors.append("Task status table requires a Markdown separator row.")
            continue
        index += 1
        while index < len(lines):
            row = markdown_cells(lines[index])
            if not row:
                break
            index += 1
            if len(row) != len(header):
                errors.append(f"Task status row {index} has {len(row)} cells; expected {len(header)}.")
                continue
            identifier_match = TASK_ID.search(plain_cell(row[columns["id"]]))
            if identifier_match is None:
                errors.append(f"Task status row {index} has no stable task ID.")
                continue
            identifier = identifier_match.group(0)
            if identifier in seen:
                errors.append(f"Duplicate task status ID: {identifier}.")
            seen.add(identifier)
            marker = plain_cell(row[columns["status"]])
            execution = plain_cell(row[columns["execution"]]).lower()
            relevance = plain_cell(row[columns["relevance"]]).lower()
            expected = TASK_STATUS_MARKERS.get(execution)
            if marker not in set(TASK_STATUS_MARKERS.values()):
                errors.append(f"{identifier}: invalid task marker {marker or '<empty>'}.")
            elif expected is None:
                errors.append(f"{identifier}: invalid execution state {execution or '<empty>'}.")
            elif marker != expected:
                errors.append(f"{identifier}: {execution} must render as {expected}, not {marker}.")
            if relevance not in TASK_RELEVANCE:
                errors.append(f"{identifier}: invalid relevance {relevance or '<empty>'}.")
            if marker == "[!]" and not meaningful_cell(row[columns["detail"]]):
                errors.append(f"{identifier}: [!] requires an attention detail.")
            if marker == "[x]" and not meaningful_cell(row[columns["evidence"]]):
                errors.append(f"{identifier}: [x] requires current evidence.")
            checked.append({"id": identifier, "marker": marker, "execution": execution,
                            "relevance": relevance})
    if not table_found:
        errors.append("No task status table with Status and ID columns was found.")
    return {"status": "invalid" if errors else "valid", "errors": errors,
            "warnings": warnings, "checked": checked}


def audit_preservation(model, root):
    errors, warnings = validate_model(model)
    preservation = model.get("preservation") if isinstance(model, dict) else None
    if errors:
        return {"status": "invalid", "errors": errors, "warnings": warnings, "checked": []}
    if not isinstance(preservation, dict):
        return {"status": "not_configured", "errors": [], "warnings": warnings,
                "checked": [], "reason": "No preservation baseline is declared."}

    project_root = Path(root)
    checked, missing = [], []
    for artifact in preservation["artifacts"]:
        if artifact["disposition"] not in {"preserve", "enhance"}:
            continue
        matches = sorted(str(path.relative_to(project_root)) for path in project_root.glob(artifact["path"]))
        checked.append({"id": artifact["id"], "path": artifact["path"], "matches": matches})
        if not matches:
            missing.append(f"{artifact['id']}: no artifact matches {artifact['path']}.")
    return {"status": "invalid" if missing else "valid", "errors": missing,
            "warnings": warnings, "checked": checked}


def inside_root(relative):
    path = Path(relative)
    return not path.is_absolute() and ".." not in path.parts


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_reference(relative, canonical):
    return Path(os.path.relpath(canonical, Path(relative).parent)).as_posix()


def imports_canonical(relative):
    return Path(relative).name in IMPORTING_ADAPTERS


def render_adapter_region(identifier, relative, canonical):
    reference = canonical_reference(relative, canonical)
    if imports_canonical(relative):
        body = f"@{reference}"
    else:
        body = f"Read [`{canonical}`]({reference}) before doing any work here. Edit that file, not this region."
    return (f"<!-- pdd:generated:begin id={identifier} source={canonical} -->\n{body}\n"
            f"<!-- pdd:generated:end id={identifier} -->")


def adapter_regions(text, identifier):
    return [match for match in GENERATED_REGION.finditer(text) if match["id"] == identifier]


def resolve_canonical(index, project_root):
    declared = index.get("canonical")
    if declared is None:
        legacy = (project_root / AGENT_CANONICAL_LEGACY).is_file()
        return AGENT_CANONICAL_LEGACY if legacy else AGENT_CANONICAL
    return declared


def audit_canonical(project_root, canonical, errors, warnings):
    if canonical not in (AGENT_CANONICAL, AGENT_CANONICAL_LEGACY):
        errors.append(f"{AGENT_INDEX} declares canonical {canonical!r}; expected {AGENT_CANONICAL}.")
        return False
    if canonical == AGENT_CANONICAL_LEGACY:
        warnings.append(f"{AGENT_CANONICAL_LEGACY} is a legacy location that hosts do not load by themselves; "
                        f"migrate to {AGENT_CANONICAL} once approved.")
    elif (project_root / AGENT_CANONICAL_LEGACY).exists():
        errors.append(f"{AGENT_CANONICAL_LEGACY} still exists beside {AGENT_CANONICAL}; keep one writable copy.")
    path = project_root / canonical
    if not path.is_file():
        errors.append(f"Missing canonical instruction file {canonical}.")
        return True
    raw = path.read_bytes()
    if not raw.strip():
        errors.append(f"{canonical} is empty.")
    if len(raw) > AGENT_SIZE_LIMIT:
        warnings.append(f"{canonical} exceeds 32 KiB, the default Codex limit; move detail into nested files.")
    return True


def audit_adapter_file(project_root, adapter, canonical, record, errors, warnings):
    identifier, relative = adapter["id"], adapter["path"]
    text = (project_root / relative).read_text(encoding="utf-8")
    ids = sorted({match["id"] for match in GENERATED_REGION.finditer(text)})
    record["managed_regions"] = ids
    regions = adapter_regions(text, identifier)
    if not ids:
        errors.append(f"{identifier}: {relative} has no pdd:generated managed region.")
        return
    if len(regions) != 1:
        errors.append(f"{identifier}: {relative} has managed regions {ids}; expected exactly one for {identifier}.")
        return

    region = regions[0]
    reference = canonical_reference(relative, canonical)
    if reference not in region["body"]:
        errors.append(f"{identifier}: {relative} never points at {canonical}.")
    elif imports_canonical(relative) and f"@{reference}" not in [line.strip() for line in region["body"].splitlines()]:
        issue = f"{identifier}: {relative} needs the import line @{reference}; a link is not loaded automatically."
        (warnings if canonical == AGENT_CANONICAL_LEGACY else errors).append(issue)

    region_hash = adapter.get("region_hash")
    if region_hash is None:
        warnings.append(f"{identifier}: no region_hash recorded; hand edits cannot be detected. "
                        "Run sync-agent-contract.")
    elif not nonempty(region_hash) or not SHA256.fullmatch(region_hash):
        errors.append(f"{identifier}: region_hash must be a SHA-256 hex digest or null.")
    elif sha256_text(region.group(0)) != region_hash:
        errors.append(f"{identifier}: the managed region of {relative} was edited by hand; "
                      f"move the change into {canonical} and regenerate.")

    source_hash = adapter.get("source_hash")
    canonical_path = project_root / canonical
    if source_hash is None:
        return
    if not nonempty(source_hash) or not SHA256.fullmatch(source_hash):
        errors.append(f"{identifier}: source_hash must be a SHA-256 hex digest or null.")
    elif canonical_path.is_file() and hashlib.sha256(canonical_path.read_bytes()).hexdigest() != source_hash:
        errors.append(f"{identifier}: {relative} was generated from a different {canonical}; regenerate it.")


def audit_agent_contract(root):
    """Check the canonical agent contract and its generated adapters."""
    project_root = Path(root)
    errors, warnings, checked = [], [], []

    def outcome():
        return {"status": "invalid" if errors else "valid", "errors": errors,
                "warnings": warnings, "checked": checked}

    index_path = project_root / AGENT_INDEX
    if not index_path.is_file():
        return {"status": "not_configured", "errors": [], "warnings": warnings, "checked": [],
                "reason": f"No {AGENT_INDEX} declares an agent contract."}
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        errors.append(f"{AGENT_INDEX} is unreadable: {exc}")
        return outcome()
    if not isinstance(index, dict):
        errors.append(f"{AGENT_INDEX} must be an object.")
        return outcome()
    if index.get("schema_version") != 1:
        errors.append(f"{AGENT_INDEX} requires schema_version 1.")

    canonical = resolve_canonical(index, project_root)
    if not audit_canonical(project_root, canonical, errors, warnings):
        return outcome()

    for key in ("rules", "context"):
        listed = index.get(key, [])
        if not isinstance(listed, list) or not all(nonempty(item) for item in listed):
            errors.append(f"{AGENT_INDEX}.{key} must be a list of paths.")
            continue
        for relative in listed:
            if not (project_root / relative).exists():
                errors.append(f"{key}: {relative} is listed in the index but missing.")

    adapters = index.get("adapters", [])
    if not isinstance(adapters, list):
        errors.append(f"{AGENT_INDEX}.adapters must be a list.")
        adapters = []

    seen = set()
    for adapter in adapters:
        if not isinstance(adapter, dict) or not all(nonempty(adapter.get(k)) for k in ("id", "path")):
            errors.append("Every adapter requires a nonempty id and path.")
            continue
        identifier, relative = adapter["id"], adapter["path"]
        if identifier in seen:
            errors.append(f"Duplicate adapter id: {identifier}.")
        seen.add(identifier)
        kind = adapter.get("kind", "file")
        checked.append({"id": identifier, "path": relative, "kind": kind})
        if kind not in ADAPTER_KINDS:
            errors.append(f"{identifier}: kind must be one of {sorted(ADAPTER_KINDS)}.")
            continue
        if not inside_root(relative):
            errors.append(f"{identifier}: adapter path must stay within the project root.")
            continue
        if Path(relative) == Path(canonical):
            errors.append(f"{identifier}: {canonical} is the canonical file and cannot also be an adapter.")
            continue

        path = project_root / relative
        if not path.is_file():
            errors.append(f"{identifier}: declared adapter {relative} is missing.")
            continue
        if kind == "symlink":
            if not path.is_symlink():
                errors.append(f"{identifier}: {relative} is declared a symlink but is a regular file.")
            elif path.resolve() != (project_root / canonical).resolve():
                errors.append(f"{identifier}: {relative} links to something other than {canonical}.")
            continue
        if path.is_symlink():
            warnings.append(f"{identifier}: {relative} is a symlink but declared a file.")
        audit_adapter_file(project_root, adapter, canonical, checked[-1], errors, warnings)
    return outcome()


def sync_agent_contract(root, force=False):
    project_root = Path(root)
    index_path = project_root / AGENT_INDEX
    index = json.loads(index_path.read_text(encoding="utf-8"))
    if not isinstance(index, dict) or index.get("schema_version") != 1 or not isinstance(index.get("adapters", []), list):
        raise ValueError(f"{AGENT_INDEX} requires schema_version 1 and an adapters list.")
    errors, warnings, pending, targets = [], [], {}, set()
    canonical = resolve_canonical(index, project_root)
    audit_canonical(project_root, canonical, errors, warnings)

    for adapter in [] if errors else index.get("adapters", []):
        if not isinstance(adapter, dict) or not all(nonempty(adapter.get(k)) for k in ("id", "path")):
            errors.append("Every adapter requires a nonempty id and path.")
            continue
        identifier, relative = adapter["id"], adapter["path"]
        path = project_root / relative
        if adapter.get("kind", "file") != "file":
            continue
        if not inside_root(relative) or path.is_symlink() or Path(relative) == Path(canonical):
            errors.append(f"{identifier}: {relative} must be a regular file inside the project, not the canonical file.")
            continue
        if Path(relative) in targets:
            errors.append(f"{identifier}: another adapter already writes {relative}.")
            continue
        targets.add(Path(relative))
        region = render_adapter_region(identifier, relative, canonical)
        content = region + "\n"
        if path.exists():
            current = path.read_text(encoding="utf-8")
            regions = adapter_regions(current, identifier)
            if len(regions) != 1:
                errors.append(f"{identifier}: {relative} exists without exactly one managed region for {identifier}; "
                              "migrate its content with approval first.")
                continue
            existing = regions[0].group(0)
            if existing != region and sha256_text(existing) != adapter.get("region_hash") and not force:
                errors.append(f"{identifier}: the managed region of {relative} differs from its recorded hash; "
                              f"move any edits into {canonical}, then rerun with --force.")
                continue
            content = current[:regions[0].start()] + region + current[regions[0].end():]
            if content == current:
                content = None
        adapter["region_hash"] = sha256_text(region)
        if adapter.get("source_hash") is not None:
            adapter["source_hash"] = hashlib.sha256((project_root / canonical).read_bytes()).hexdigest()
        if content is not None:
            pending[relative] = content

    if errors:
        return {"status": "invalid", "errors": errors, "warnings": warnings, "written": []}
    serialized = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    if serialized != index_path.read_text(encoding="utf-8"):
        pending[AGENT_INDEX] = serialized
    for relative, content in pending.items():
        path = project_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return {"status": "valid", "errors": [], "warnings": warnings, "written": sorted(pending)}


def evaluate_build(build, failures, blockers):
    status = build.get("status") if isinstance(build, dict) else None
    if status == "fail":
        failures.append("build: failed check.")
    elif status == "not_applicable":
        if not nonempty(build.get("reason")):
            blockers.append("build: not_applicable requires a reason.")
    elif status != "pass":
        blockers.append("build: a passing build or an explicit not_applicable reason is required.")
    elif not strings(build.get("artifacts")) or not build["artifacts"]:
        blockers.append("build: artifact references are missing.")


def evaluate_review(review, required, failures, blockers):
    status = review.get("status") if isinstance(review, dict) else None
    if status not in ("pass", "fail", "inconclusive"):
        if required:
            blockers.append("review: an independent review with status pass is required (critical requirement, stored data, or manual_review).")
        elif status != "not_run" or not nonempty(review.get("reason")):
            blockers.append("review: record the independent review, or not_run with the reason.")
        return False
    findings = len(failures) + len(blockers)
    if status == "fail":
        failures.append("review: independent review rejected the change.")
    elif status != "pass":
        blockers.append("review: independent review did not pass.")
    reviewer, author = review.get("reviewer"), review.get("author")
    if not nonempty(reviewer) or not nonempty(author):
        blockers.append("review: reviewer and author are required.")
    elif reviewer.strip().casefold() == author.strip().casefold():
        blockers.append("review: the author cannot be the independent reviewer; if no review is required, record not_run with the reason.")
    if not strings(review.get("artifacts")) or not review["artifacts"]:
        blockers.append("review: artifact references are missing.")
    return len(failures) + len(blockers) == findings


def evaluate_gate(model, report, task_id, spec_hash, source_hash):
    failures, blockers, confidences = [], [], []
    reviewed = None

    def outcome():
        status = "fail" if failures else "inconclusive" if blockers else "pass"
        return {"status": status, "task_id": task_id, "failures": failures, "blockers": blockers,
                "minimum_criterion_confidence": min(confidences) if confidences else None,
                "reviewed": reviewed,
                "scope": "Supplied metadata only; independently verify artifacts, review, calibration, and dependency state."}

    errors, _ = validate_model(model)
    if errors:
        blockers.extend(errors)
        return outcome()
    task = next((t for t in model["tasks"] if t["id"] == task_id), None)
    if task is None or not isinstance(report, dict):
        blockers.append("Unknown task or unusable evidence report.")
        return outcome()
    if type(report.get("schema_version")) is not int or report.get("schema_version") != 1:
        blockers.append("Evidence schema_version must be integer 1.")
    if report.get("task_id") != task_id:
        blockers.append("Evidence belongs to a different task.")
    for field, expected in (("spec_hash", spec_hash), ("source_hash", source_hash)):
        if not isinstance(expected, str) or SHA256.fullmatch(expected) is None:
            blockers.append(f"Current {field} must be a SHA-256 digest.")
        if report.get(field) != expected:
            blockers.append(f"Missing or stale {field}.")
    if blockers:
        return outcome()

    decisions = {d["id"]: d for d in model["decisions"]}
    for identifier in task["decision_ids"]:
        if decisions[identifier]["status"] != "accepted":
            blockers.append(f"Decision {identifier} is not accepted.")

    expected = {c["id"]: (r, c) for r in model["requirements"] for c in r["acceptance"]}
    policy = completion_policy(model["verification"])
    bases = {cid: policy[expected[cid][0]["risk"]] for cid in task["acceptance_ids"]}
    if "calibrated" in bases.values():
        calibration = report.get("calibration")
        if not isinstance(calibration, dict) or calibration.get("status") != "validated" or calibration.get("applicable") is not True:
            blockers.append("Applicable validated calibration is unavailable.")
        elif not all(nonempty(calibration.get(k)) for k in ("id", "artifact", "evaluator_version")):
            blockers.append("Calibration provenance is incomplete.")
    evidence_based = "evidence" in bases.values()
    if evidence_based:
        evaluate_build(report.get("build"), failures, blockers)
    critical = evidence_based and any(r["risk"] == "critical" for r in model["requirements"] if r["id"] in task["requirement_ids"])
    requested = any("manual_review" in expected[cid][1]["verification"] for cid in bases)
    required = critical or requested or model["verification"].get("stored_data") in task["requirement_ids"]
    if evidence_based or required:
        reviewed = evaluate_review(report.get("review"), required, failures, blockers)

    records = report.get("criteria")
    if not isinstance(records, list):
        blockers.append("Criterion evidence is missing.")
        return outcome()
    evidence = {}
    for record in records:
        if not isinstance(record, dict) or not nonempty(record.get("id")):
            blockers.append("Unusable criterion evidence entry.")
            continue
        identifier = record["id"]
        if identifier in evidence:
            blockers.append(f"Duplicate criterion evidence: {identifier}.")
        evidence[identifier] = record
    if set(evidence) != set(task["acceptance_ids"]):
        blockers.append("Evidence criteria must exactly match the scoped task criteria.")

    for identifier in task["acceptance_ids"]:
        if identifier not in evidence:
            continue
        requirement, criterion = expected[identifier]
        record = evidence[identifier]
        status = record.get("status")
        if status == "fail":
            failures.append(f"{identifier}: confirmed criterion failure.")
        elif status != "pass":
            blockers.append(f"{identifier}: criterion did not pass.")
        if record.get("analysis_complete") is not True:
            blockers.append(f"{identifier}: analysis is incomplete.")
        if bases[identifier] == "calibrated":
            confidence = record.get("confidence")
            if not score(confidence):
                blockers.append(f"{identifier}: finite measured confidence is unavailable.")
            else:
                confidences.append(confidence)
                threshold = model["verification"]["thresholds"][requirement["risk"]]
                if confidence < threshold:
                    blockers.append(f"{identifier}: confidence {confidence} is below {threshold}.")
        checks = record.get("checks")
        if not isinstance(checks, list):
            blockers.append(f"{identifier}: verification checks are missing.")
            continue
        seen = set()
        for check in checks:
            if not isinstance(check, dict) or not nonempty(check.get("method")):
                blockers.append(f"{identifier}: unusable verification check.")
                continue
            method = check["method"]
            seen.add(method)
            check_status = check.get("status")
            if check_status == "fail":
                failures.append(f"{identifier}/{method}: failed check.")
            elif check_status != "pass":
                blockers.append(f"{identifier}/{method}: check did not pass.")
            artifacts = check.get("artifacts")
            if not strings(artifacts) or not artifacts:
                blockers.append(f"{identifier}/{method}: artifact references are missing.")
        for method in set(criterion["verification"]) - seen:
            blockers.append(f"{identifier}: required {method} check is missing.")
        if bases[identifier] == "evidence" and not seen & EXECUTED_METHODS:
            blockers.append(f"{identifier}: an executed behavioral_test or device_observation is required.")
    return outcome()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("model")
    audit = commands.add_parser("audit-preservation")
    audit.add_argument("model")
    audit.add_argument("--root", default=".")
    status_audit = commands.add_parser("audit-task-status")
    status_audit.add_argument("index")
    agent_audit = commands.add_parser("audit-agent-contract")
    agent_audit.add_argument("--root", default=".")
    agent_sync = commands.add_parser("sync-agent-contract")
    agent_sync.add_argument("--root", default=".")
    agent_sync.add_argument("--force", action="store_true")
    gate = commands.add_parser("gate")
    gate.add_argument("model")
    gate.add_argument("report")
    gate.add_argument("--task", required=True)
    gate.add_argument("--source-hash", required=True)
    args = parser.parse_args()
    try:
        if args.command == "audit-task-status":
            result = audit_task_status_index(args.index)
            code = 1 if result["status"] == "invalid" else 0
        elif args.command == "audit-agent-contract":
            result = audit_agent_contract(args.root)
            code = {"valid": 0, "invalid": 1, "not_configured": 2}[result["status"]]
        elif args.command == "sync-agent-contract":
            result = sync_agent_contract(args.root, args.force)
            code = 1 if result["status"] == "invalid" else 0
        else:
            model = load(args.model)
        if args.command == "validate":
            errors, warnings = validate_model(model)
            result = {"status": "invalid" if errors else "valid", "errors": errors, "warnings": warnings}
            code = 1 if errors else 0
        elif args.command == "audit-preservation":
            result = audit_preservation(model, args.root)
            code = {"valid": 0, "invalid": 1, "not_configured": 2}[result["status"]]
        elif args.command == "gate":
            spec_hash = hashlib.sha256(Path(args.model).read_bytes()).hexdigest()
            result = evaluate_gate(model, load(args.report), args.task, spec_hash, args.source_hash)
            code = {"pass": 0, "fail": 1, "inconclusive": 2}[result["status"]]
    except (OSError, ValueError) as exc:
        result, code = {"status": "inconclusive", "error": str(exc)}, 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
