from datetime import date, timedelta


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_trade_lifecycle_and_rejections(client):
    future_date = (date.today() + timedelta(days=90)).isoformat()
    past_date = (date.today() - timedelta(days=10)).isoformat()

    # 1. Reject past maturity date
    bad_maturity = client.post(
        "/trades",
        json={
            "trade_id": "T10",
            "version": 1,
            "counter_party_id": "CP-1",
            "portfolio_id": "B1",
            "maturity_date": past_date,
        },
    )
    assert bad_maturity.status_code == 422
    assert bad_maturity.json()["detail"]["code"] == "PAST_MATURITY_DATE"

    # 2. Insert v1 and v2
    v1 = client.post(
        "/trades",
        json={
            "trade_id": "T10",
            "version": 1,
            "counter_party_id": "CP-1",
            "portfolio_id": "B1",
            "maturity_date": future_date,
        },
    )
    assert v1.status_code == 201
    assert v1.json()["expired"] == "N"

    v2 = client.post(
        "/trades",
        json={
            "trade_id": "T10",
            "version": 2,
            "counter_party_id": "CP-2",
            "portfolio_id": "B1",
            "maturity_date": future_date,
        },
    )
    assert v2.status_code == 201

    # 3. Reject v1 once v2 exists
    lower_v1 = client.post(
        "/trades",
        json={
            "trade_id": "T10",
            "version": 1,
            "counter_party_id": "CP-1",
            "portfolio_id": "B1",
            "maturity_date": future_date,
        },
    )
    assert lower_v1.status_code == 409
    assert lower_v1.json()["detail"]["code"] == "LOWER_VERSION_REJECTED"

    # 4. Replace v2 in place
    replace_v2 = client.post(
        "/trades",
        json={
            "trade_id": "T10",
            "version": 2,
            "counter_party_id": "CP-2-REPLACED",
            "portfolio_id": "B2",
            "maturity_date": future_date,
        },
    )
    assert replace_v2.status_code == 201
    assert replace_v2.json()["counter_party_id"] == "CP-2-REPLACED"
    assert replace_v2.json()["portfolio_id"] == "B2"

    all_trades = client.get("/trades", params={"trade_id": "T10"})
    assert all_trades.status_code == 200
    assert len(all_trades.json()) == 2
