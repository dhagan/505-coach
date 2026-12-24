"""Versioned, validated settings for benchmark cohort selection."""
import hashlib
import json
from pathlib import Path

from .fleet_inventory import SAIL

DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "analysis-defaults.json"
APPROVED_COHORT_SIZE = 15
FIELDS = {"schema_version", "subject_sail", "overall_cohort_size",
          "race_cohort_size", "individual_reference_sail"}


def resolve(path=None, *, subject=None, overall_size=None, race_size=None,
            individual=None):
    source = Path(path) if path is not None else DEFAULT_CONFIG
    raw = source.read_bytes()
    base = json.loads(raw)
    if not isinstance(base, dict) or set(base) != FIELDS or base["schema_version"] != "analysis-config-1":
        raise ValueError("unsupported configuration schema or fields")
    config = dict(base)
    overrides = dict(subject_sail=subject, overall_cohort_size=overall_size,
                     race_cohort_size=race_size, individual_reference_sail=individual)
    config.update({k: v for k, v in overrides.items() if v is not None})
    if not isinstance(config["subject_sail"], str) or not SAIL.fullmatch(config["subject_sail"]):
        raise ValueError("subject must be an exact sail identity")
    for name in ("overall_cohort_size", "race_cohort_size"):
        if type(config[name]) is not int or config[name] <= 0:
            raise ValueError(f"{name} must be a positive integer")
    ref = config["individual_reference_sail"]
    if ref is not None and (not isinstance(ref, str) or not SAIL.fullmatch(ref)):
        raise ValueError("individual reference must be an exact sail identity or null")
    if ref == config["subject_sail"]:
        raise ValueError("individual reference must not be the subject")
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":")).encode()
    is_project_default = source.resolve() == DEFAULT_CONFIG.resolve()
    provenance = dict(
        config_source="project_default" if is_project_default else "custom",
        config_file_sha256=hashlib.sha256(raw).hexdigest(),
        effective_config_sha256=hashlib.sha256(canonical).hexdigest(),
        overrides={k: v for k, v in overrides.items() if v is not None},
        overall_size_status="approved_default" if is_project_default and
            config["overall_cohort_size"] == APPROVED_COHORT_SIZE else "configured",
        race_size_status="approved_default" if is_project_default and
            config["race_cohort_size"] == APPROVED_COHORT_SIZE else "configured",
    )
    return config, provenance
