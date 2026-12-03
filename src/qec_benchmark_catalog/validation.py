"""Schema and circuit consistency checks, distinct from numerical reproduction."""
from __future__ import annotations

import json
import math
from importlib.resources import files
from typing import Any

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import stim
from jsonschema import Draft202012Validator, validators
from jsonschema.exceptions import SchemaError as JsonSchemaError
from referencing import Registry
from referencing.exceptions import Unresolvable

from .errors import IntegrityError, SchemaError


_PARAMETER_VALIDATOR = validators.extend(Draft202012Validator, type_checker=
    Draft202012Validator.TYPE_CHECKER.redefine("integer", lambda _, value: type(value) is int)
    .redefine("number", lambda _, value: type(value) in (int, float) and math.isfinite(value)))


def _check_local_references(value: Any, recipe_id: str) -> None:
    """Keep parameter schemas self-contained and offline, including nested schemas."""
    if isinstance(value, dict):
        for key, child in value.items():
            if key in ("$ref", "$dynamicRef", "$recursiveRef"):
                if not isinstance(child, str) or not child.startswith("#"):
                    raise SchemaError(f"Only local fragment schema references are allowed: {recipe_id}")
            _check_local_references(child, recipe_id)
    elif isinstance(value, list):
        for child in value:
            _check_local_references(child, recipe_id)


def parameter_errors(schema: dict, parameters: dict) -> list:
    """Validate parameters with strict numeric types and no remote schema retrieval."""
    try:
        return list(_PARAMETER_VALIDATOR(schema, registry=Registry()).iter_errors(parameters))
    except Unresolvable as exc:
        raise SchemaError(f"Unresolvable local parameter-schema reference: {exc}") from exc


def schema_document(name: str, version: str = "0.2.0") -> dict:
    if version not in ("0.1.0", "0.2.0"):
        raise SchemaError(f"Unsupported schema version {version!r}")
    filename = f"{name}-0.1.0.schema.json" if version == "0.1.0" else f"{name}.schema.json"
    return json.loads(files("qec_benchmark_catalog").joinpath(
        "data", "schemas", filename).read_text(encoding="utf-8"))


def validate_document(document: dict, name: str) -> None:
    validator = Draft202012Validator(schema_document(name, document.get("schema_version", "0.2.0")))
    errors = sorted(validator.iter_errors(document), key=lambda e: str(list(e.path)))
    if errors:
        details = "; ".join(f"{'.'.join(map(str, e.path)) or '$'}: {e.message}"
                            for e in errors[:8])
        raise SchemaError(f"Invalid {name}: {details}")


def validate_catalog(document: dict) -> None:
    validate_document(document, "catalog")
    sources = {source["id"]: source for source in document["sources"]}
    if len(sources) != len(document["sources"]):
        raise SchemaError("Source IDs must be unique")
    paper_ids: set[str] = set()
    for record in document.get("paper_data", []):
        if record["id"] in paper_ids or record["source_id"] not in sources:
            raise SchemaError("Duplicate paper-data ID or unknown paper-data source")
        paper_ids.add(record["id"])
    recipes: set[str] = set()
    for recipe in document["recipes"]:
        if recipe["id"] in recipes:
            raise SchemaError(f"Duplicate recipe ID: {recipe['id']}")
        recipes.add(recipe["id"])
        if recipe["source_id"] not in sources:
            raise SchemaError(f"Unknown source_id for {recipe['id']}")
        _check_local_references(recipe["parameter_schema"], recipe["id"])
        try:
            Draft202012Validator.check_schema(recipe["parameter_schema"])
        except JsonSchemaError as exc:
            raise SchemaError(f"Invalid parameter schema in {recipe['id']}: {exc.message}") from exc
        if recipe["parameter_schema"].get("additionalProperties") is not False:
            raise SchemaError(f"Parameters must reject unknown keys: {recipe['id']}")
        seen_artifacts: set[str] = set()
        seen_parameters: set[str] = set()
        for artifact in recipe.get("artifacts", []):
            if artifact["id"] in seen_artifacts:
                raise SchemaError(f"Duplicate artifact ID in {recipe['id']}")
            seen_artifacts.add(artifact["id"])
            key = json.dumps(artifact["parameters"], sort_keys=True)
            if key in seen_parameters:
                raise SchemaError(f"Ambiguous artifact parameters in {recipe['id']}: {key}")
            seen_parameters.add(key)
            errors = parameter_errors(recipe["parameter_schema"], artifact["parameters"])
            if errors:
                raise SchemaError(f"Artifact parameters violate {recipe['id']}: {errors[0].message}")


def circuit_checks(circuit: stim.Circuit, structure: dict[str, Any], *,
                   strict_dem: bool = False) -> list[dict]:
    """Check ordering-sensitive metadata and optionally exact DEM conversion."""
    import stim
    checks = [{"name": "stim_parse", "status": "passed", "stim_version": stim.__version__}]
    if circuit.num_detectors <= 0 or circuit.num_observables <= 0:
        raise IntegrityError("A memory circuit must have detectors and logical observables")
    for field_name, expected in (("detector_bases", circuit.num_detectors),
                                 ("observable_labels", circuit.num_observables)):
        values = structure.get(field_name)
        if values is not None and len(values) != expected:
            raise IntegrityError(f"{field_name} has length {len(values)}; expected {expected}")
    labels = structure.get("detector_bases")
    if labels is not None and any(v not in ("X", "Y", "Z", None) for v in labels):
        raise IntegrityError("detector_bases must contain X, Y, Z, or null")
    known_sets: list[set[int]] = []
    for field_name in ("data_qubit_ids", "x_ancilla_ids", "z_ancilla_ids"):
        values = structure.get(field_name)
        if values is None:
            continue
        if any(type(q) is not int or q < 0 or q >= circuit.num_qubits for q in values):
            raise IntegrityError(f"Invalid qubit ID in {field_name}")
        if len(values) != len(set(values)):
            raise IntegrityError(f"Duplicate qubit ID in {field_name}")
        known_sets.append(set(values))
    for i, first in enumerate(known_sets):
        for second in known_sets[i + 1:]:
            if first & second:
                raise IntegrityError("Declared data and ancilla roles overlap")
    checks.append({"name": "structural_metadata", "status": "passed"})
    if strict_dem:
        try:
            dem = circuit.detector_error_model(decompose_errors=False,
                approximate_disjoint_errors=False, allow_gauge_detectors=False)
        except ValueError as exc:
            raise IntegrityError(f"Strict raw DEM conversion failed: {exc}") from exc
        if dem.num_detectors != circuit.num_detectors or dem.num_observables != circuit.num_observables:
            raise IntegrityError("DEM dimensions differ from the circuit")
        checks.append({"name": "strict_raw_dem", "status": "passed", "options": {
            "decompose_errors": False, "approximate_disjoint_errors": False,
            "allow_gauge_detectors": False}, "stim_version": stim.__version__})
    return checks
