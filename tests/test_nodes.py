"""
Minnow Test Nodes
"""
def test_heartbeat_and_list(client):
    """Test heartbeat and list"""
    payload = {
        "name": "test-node-1",
        "cpus_total": 8,
        "mem_total_mb": 16384,
        "gpus_total": 0,
        "gpu_labels": [],
        "features": {"gpu": "false", "zone": "az1"},
        "agent_version": "0.1.0"
    }
    r = client.post("/api/v1/nodes/heartbeat", json=payload)
    assert r.status_code == 200
    # List
    r = client.get("/api/v1/nodes")
    assert r.status_code == 200
    nodes = r.json()
    assert any(n["name"] == "test-node-1" for n in nodes)
