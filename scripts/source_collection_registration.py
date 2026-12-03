from __future__ import annotations
import re, unicodedata
from collections.abc import Iterable, Mapping
from typing import Any

ELIGIBLE_LIFECYCLE_STATES={"verified","production"}

def canonical_service_id(value:Any)->str:
    normalized=unicodedata.normalize("NFKC",str(value)).strip().lower()
    return re.sub(r"[^a-z0-9]+","",normalized)

def required_collection_services(service_ids:Iterable[str],lifecycle_services:Mapping[str,Any])->list[str]:
    """Only enabled verified/production Source services require Collection registration."""
    result=set()
    for sid in service_ids:
        record=lifecycle_services.get(sid)
        if not isinstance(record,Mapping): raise ValueError(f"{sid}: lifecycle record must be a mapping")
        state=str(record.get("state") or "review").strip().lower()
        if record.get("enabled") is True and state in ELIGIBLE_LIFECYCLE_STATES:
            value=canonical_service_id(sid)
            if not value: raise ValueError(f"{sid!r}: canonical service ID is empty")
            result.add(value)
    return sorted(result)
