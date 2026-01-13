def test_messages_pagination_and_filters():
    # Assuming some data exists from previous tests or setup
    response = client.get("/messages?limit=1&offset=0")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert len(data["data"]) <= 1

def test_messages_search_filter():
    response = client.get("/messages?q=Hello")
    assert response.status_code == 200
    for msg in response.json()["data"]:
        assert "Hello" in msg["text"]