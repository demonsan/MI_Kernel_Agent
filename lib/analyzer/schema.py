"""
schema.py — stdlib "jsonschema-ish" subset validator (analyzer v0.1).

Supports exactly: type, properties, required, additionalProperties, items,
enum, const, oneOf, and local "$ref" into "#/definitions/...".
Raises ValueError on an unsupported schema keyword (fail loudly, never skip).

Signature per ENGINE_INTERFACE.md section 2.1.
"""

from __future__ import annotations

from typing import Any

_SUPPORTED_KEYWORDS = frozenset({
    "type", "properties", "required", "additionalProperties", "items",
    "enum", "const", "oneOf", "$ref",
    # descriptive-only keywords: never affect validation
    "description", "title", "$schema_dialect", "definitions",
    "classification", "schema_version",
})

_TYPE_NAMES = frozenset({
    "object", "array", "string", "integer", "number", "boolean", "null",
})


def _resolve_ref(schema: dict, root: dict, path: str) -> dict:
    ref = schema["$ref"]
    if not ref.startswith("#/"):
        raise ValueError(f"{path}: unsupported $ref (only local '#/definitions/...' allowed): {ref}")
    node: Any = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ValueError(f"{path}: unresolvable $ref: {ref}")
        node = node[part]
    if not isinstance(node, dict):
        raise ValueError(f"{path}: $ref target is not a schema object: {ref}")
    return node


def _type_ok(value: Any, type_names: list) -> bool:
    for name in type_names:
        if name == "integer":
            # bool is an int subclass; integer means a true int (schema convention)
            if isinstance(value, bool):
                continue
            if isinstance(value, int):
                return True
        elif name == "number":
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)):
                return True
        elif name == "boolean":
            if isinstance(value, bool):
                return True
        elif name == "string":
            if isinstance(value, str):
                return True
        elif name == "object":
            if isinstance(value, dict):
                return True
        elif name == "array":
            if isinstance(value, list):
                return True
        elif name == "null":
            if value is None:
                return True
        else:
            raise ValueError(f"unsupported type name {name!r}")
    return False


def validate(instance: Any, schema: dict, *, path: str = "$",
             _root: dict | None = None) -> list[str]:
    """Return a list of human-readable errors; empty list means valid.

    Raises ValueError on an unsupported schema keyword.
    """
    if not isinstance(schema, dict):
        raise ValueError(f"{path}: schema fragment is not an object")
    root = _root if _root is not None else schema
    if _root is None and "definitions" in schema and "$ref" not in schema:
        root = schema
    errors: list[str] = []

    # unsupported keyword check (fail loudly)
    for key in schema:
        if key not in _SUPPORTED_KEYWORDS:
            raise ValueError(
                f"{path}: unsupported schema keyword {key!r} "
                f"(supported: type, properties, required, additionalProperties, "
                f"items, enum, const, oneOf, $ref)"
            )

    if "$ref" in schema:
        target = _resolve_ref(schema, root, path)
        return validate(instance, target, path=path, _root=root)

    if "type" in schema:
        declared = schema["type"]
        if isinstance(declared, str):
            type_names = [declared]
        elif isinstance(declared, list) and declared and all(isinstance(t, str) for t in declared):
            type_names = declared
        else:
            raise ValueError(f"{path}: invalid 'type' declaration: {declared!r}")
        for name in type_names:
            if name not in _TYPE_NAMES:
                raise ValueError(f"{path}: unsupported type name {name!r}")
        if not _type_ok(instance, type_names):
            errors.append(
                f"{path}: expected type {'|'.join(type_names)}, got {type(instance).__name__}"
            )
            return errors  # further checks are meaningless on a type mismatch

    if "const" in schema:
        expected = schema["const"]
        if instance != expected or isinstance(instance, bool) != isinstance(expected, bool):
            errors.append(f"{path}: must equal {expected!r}, got {instance!r}")

    if "enum" in schema:
        allowed = schema["enum"]
        if instance not in allowed:
            # bool/int cross-match guard (True == 1 in Python)
            ok = False
            for a in allowed:
                if type(a) is type(instance) and a == instance:
                    ok = True
                    break
                if isinstance(a, bool) == isinstance(instance, bool) and a == instance:
                    ok = True
                    break
            if not ok:
                errors.append(f"{path}: {instance!r} not in enum {allowed!r}")

    if "oneOf" in schema:
        branches = schema["oneOf"]
        if not isinstance(branches, list):
            raise ValueError(f"{path}: oneOf must be a list of schemas")
        matched = 0
        branch_errors: list[str] = []
        for i, branch in enumerate(branches):
            branch_errs = validate(instance, branch, path=f"{path}/oneOf[{i}]", _root=root)
            if not branch_errs:
                matched += 1
            else:
                branch_errors.extend(branch_errs)
        if matched != 1:
            errors.append(
                f"{path}: matched {matched} oneOf branches (exactly 1 required); "
                f"branch errors: {'; '.join(branch_errors[:6])}"
            )

    if isinstance(instance, dict):
        props = schema.get("properties", {})
        if not isinstance(props, dict):
            raise ValueError(f"{path}: 'properties' must be an object")
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required property {key!r}")
        additional = schema.get("additionalProperties", True)
        if additional is False:
            for key in instance:
                if key not in props:
                    errors.append(f"{path}: additional property {key!r} not allowed")
        for name, sub in props.items():
            if name in instance:
                errors.extend(
                    validate(instance[name], sub, path=f"{path}.{name}", _root=root)
                )

    if isinstance(instance, list):
        items = schema.get("items")
        if items is not None:
            if not isinstance(items, dict):
                raise ValueError(f"{path}: 'items' must be a schema object")
            for i, element in enumerate(instance):
                errors.extend(
                    validate(element, items, path=f"{path}[{i}]", _root=root)
                )

    return errors