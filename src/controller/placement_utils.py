"""
Minnow Placement Utils
"""
from typing import Dict

# Very small AND-only parser: "a=b && c=d". Spaces optional, keys/values alnum/_/-
def parse_kv_and(expr: str | None) -> Dict[str, str]:
    """Parse AND-only expression"""
    if not expr:
        return {}
    parts = [p.strip() for p in expr.replace("&&", "&").split("&") if p.strip()]
    kv = {}
    for p in parts:
        if "=" not in p:
            # Treat flag as flag=True
            k, v = p, "true"
        else:
            k, v = p.split("=", 1)
        kv[k.strip()] = v.strip()
    return kv

def match_kv(features: Dict[str, str], kv: Dict[str, str]) -> bool:
    """Match features against a dictionary of key-value pairs"""
    for k, v in kv.items():
        if k not in features:
            return False
        if str(features[k]).lower() != str(v).lower():
            return False
    return True

def match_partition_selector(features: Dict[str, str], selector: str) -> bool:
    """Match partition selector against a dictionary of features"""
    # same AND semantics as constraints, "*" means match all
    if not selector or selector == "*":
        return True
    return match_kv(features, parse_kv_and(selector))
