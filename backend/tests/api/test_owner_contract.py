import pytest

pytestmark = pytest.mark.asyncio


async def test_merchant_rules_are_private(async_client, user_a, user_b):
    path = "/financial/categorize/feedback"
    correction = dict(merchant="Test Diner XYZ", category="money_spent", subcategory="Personal")
    assert (await async_client.post(path, json=correction)).status_code == 401
    assert (await async_client.post(path, json=correction, headers=user_a["headers"])).status_code == 200
    for user, expected in ((user_a, True), (user_b, False), (None, False)):
        response = await async_client.post("/financial/ingest", headers=user["headers"] if user else {},
            files={"file": ("demo.csv", b"Date,Narration,Type,Amount\n2026-01-01,Test Diner XYZ,debit,8")})
        assert response.headers["cache-control"] == "no-store"
        assert (response.json()["transactions"][0]["method"] == "adaptive_user_rule") is expected


async def test_file_limit(async_client):
    response = await async_client.post("/financial/ingest", files={"file":("large.csv",b"x"*(5*1024*1024+1))})
    assert response.status_code == 413


async def test_conversation_requires_owner(async_client, user_a, user_b):
    result = await async_client.post("/chat/conversations", headers=user_a["headers"], json={"title":"Private"})
    cid = result.json()["id"]
    payload = {"question":"Monthly surplus?", "months":[{"month":"2026-01","active_income":1000}],
               "conversation_id":cid}
    assert (await async_client.post("/chat/stream", json=payload)).status_code == 401
    assert (await async_client.post("/chat/stream", headers=user_b["headers"], json=payload)).status_code == 404
    other = await async_client.post("/chat/messages", headers=user_b["headers"],
        json=dict(role="user", content="synthetic", conversation_id=cid))
    assert other.status_code == 404
    assert (await async_client.post("/chat/stream", headers=user_a["headers"], json=payload)).status_code == 200
    data = await async_client.get(f"/chat/conversations/{cid}/messages", headers=user_a["headers"])
    assert sorted(m["role"] for m in data.json()) == ["assistant", "user"]


@pytest.mark.parametrize("amount", ["1.001", "NaN", "10000000000.00"])
async def test_month_money_precision(async_client, user_a, amount):
    response = await async_client.post("/financial/months", headers=user_a["headers"],
        json={"month":"2026-09", "money_spent":amount})
    assert response.status_code == 422
