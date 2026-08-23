from __future__ import annotations

import importlib
import re

from epsin.models import Extractor, Source


def _name_to_module_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _snake_to_module(key: str) -> str:
    return f"epsin.extractors.{key}"


def resolve(source: Source) -> Extractor:
    if source.extractor:
        return _import_extractor(source.extractor)

    key = _name_to_module_key(source.name)
    module_name = _snake_to_module(key)
    try:
        return _import_extractor(module_name)
    except (ImportError, AttributeError):
        pass

    from epsin.extractors.generic import GenericExtractor

    return GenericExtractor()


def _import_extractor(dotted: str) -> Extractor:
    module_path, _, class_name = dotted.rpartition(".")
    mod = importlib.import_module(module_path)
    cls = getattr(mod, class_name)
    return cls()


__all__ = ["resolve"]
