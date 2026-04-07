from app import app


def test_homepage_loads():
    client = app.test_client()
    response = client.get("/")

    assert response.status_code == 200
    assert b"Starter E-commerce Website" in response.data


def test_add_and_checkout_flow():
    client = app.test_client()

    add_response = client.post("/cart/add", data={"product_id": "1", "quantity": "2"}, follow_redirects=True)
    assert add_response.status_code == 200
    assert b"Classic T-Shirt" in add_response.data

    checkout_response = client.post("/checkout", follow_redirects=True)
    assert checkout_response.status_code == 200
    assert b"Order placed successfully" in checkout_response.data
