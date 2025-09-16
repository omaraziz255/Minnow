"""
Minnow Test Constraints
"""
from src.controller.placement_utils import parse_kv_and, match_kv

def test_parse_and_match():
    """Test parse and match"""
    kv = parse_kv_and("gpu=true && zone=az1 && gpu_type=A100")
    node = {"gpu": "true", "zone": "az1", "gpu_type": "A100"}
    assert match_kv(node, kv)
    node2 = {"gpu": "true", "zone": "az2", "gpu_type": "A100"}
    assert not match_kv(node2, kv)

def test_flag_sugar():
    """Test flag sugar"""
    kv = parse_kv_and("ib")
    assert kv == {"ib": "true"}
