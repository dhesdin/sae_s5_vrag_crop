from fastapi.testclient import TestClient

from backend.app import App

FRONT_ORIGIN = "http://localhost:5173"


def test_cors_allows_front_origin():
    client = TestClient(App())

    response = client.options(
        "/requests/",
        headers={"Origin": FRONT_ORIGIN, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == FRONT_ORIGIN


def test_dataset_image_is_served():
    client = TestClient(App())

    response = client.get("/dataset/market_0.jpg")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
