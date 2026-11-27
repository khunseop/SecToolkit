from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _post(list_a, list_b):
    response = client.post("/api/ip-intersect", json={"list_a": list_a, "list_b": list_b})
    assert response.status_code == 200
    return response.json()


def test_ip_intersect_partial_cidr_vs_single():
    data = _post("10.0.0.0/24", "10.0.0.50\n192.168.1.1")
    assert len(data["results"]) == 1
    r = data["results"][0]
    assert r["source_a"] == "10.0.0.0/24"
    assert r["status"] == "partial"
    assert r["overlap"] == "10.0.0.50"
    assert r["matched_b"] == ["10.0.0.50"]


def test_ip_intersect_full_range():
    data = _post("172.16.0.100-172.16.0.200", "172.16.0.0-172.16.0.255")
    r = data["results"][0]
    assert r["status"] == "full"
    assert r["overlap"] == "172.16.0.100 - 172.16.0.200"


def test_ip_intersect_none():
    data = _post("8.8.8.8", "1.1.1.0/24")
    r = data["results"][0]
    assert r["status"] == "none"
    assert r["overlap"] == ""
    assert r["matched_b"] == []


def test_ip_intersect_mixed_per_a_item():
    data = _post("1.1.1.0/24\n8.8.8.8", "1.1.1.100-1.1.2.0\n8.8.0.0/16")
    by_a = {r["source_a"]: r for r in data["results"]}
    assert by_a["1.1.1.0/24"]["status"] == "partial"
    assert by_a["1.1.1.0/24"]["overlap"] == "1.1.1.100 - 1.1.1.255"
    assert by_a["8.8.8.8"]["status"] == "full"
    assert by_a["8.8.8.8"]["overlap"] == "8.8.8.8"


def test_ip_intersect_merges_multiple_b_items():
    data = _post(
        "10.0.0.0/24",
        "10.0.0.0-10.0.0.100\n10.0.0.101\n10.0.0.102-10.0.0.255",
    )
    r = data["results"][0]
    assert r["status"] == "full"
    assert r["overlap"] == "10.0.0.0 - 10.0.0.255"
    assert len(r["matched_b"]) == 3


def test_ip_intersect_keeps_every_a_row():
    data = _post("10.0.0.0/24\nnot-an-ip\n\n10.0.0.9-10.0.0.1\n8.8.8.8\n\n", "10.0.0.1\nxx")
    assert [r["status"] for r in data["results"]] == ["partial", "error", "blank", "error", "none"]
    assert [r["source_a"] for r in data["results"]] == ["10.0.0.0/24", "not-an-ip", "", "10.0.0.9-10.0.0.1", "8.8.8.8"]
    assert data["errors"]["a"] == ["not-an-ip", "10.0.0.9-10.0.0.1"]
    assert data["errors"]["b"] == ["xx"]
