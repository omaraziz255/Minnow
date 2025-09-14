"""
Minnow Test Jobs
"""
def test_submit_and_get_job(client):
    """Test submit and get job"""
    payload = {
        "name": "train",
        "user": "omar",
        "partition": "cpu",
        "cpus": 2,
        "mem_mb": 2048,
        "gpus": 0,
        "time_limit_s": 600,
        "cmd": "echo hello",
        "env": {},
    }
    r = client.post("/api/v1/jobs", json=payload)
    assert r.status_code == 200
    job = r.json()
    job_id = job["id"]
    assert job["state"] == "pending"

    r = client.get(f"/api/v1/jobs/{job_id}")
    assert r.status_code == 200
    got = r.json()
    assert got["id"] == job_id

    r = client.post(f"/api/v1/jobs/{job_id}/cancel")
    assert r.status_code == 200
    assert r.json()["state"] == "cancelled"
    