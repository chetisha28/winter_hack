"""End-to-end tests for Auth, Groups, Members, Expenses, Balances, Settlements, and Dashboard."""

from fastapi.testclient import TestClient


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register(client: TestClient, name: str, email: str, password: str = "secret123") -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_register_login_and_jwt_me(client: TestClient) -> None:
    reg = _register(client, "User A", "a@example.com")
    assert reg["access_token"]
    assert reg["user"]["email"] == "a@example.com"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "a@example.com", "password": "secret123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers=_auth_header(token))
    assert me.status_code == 200
    assert me.json()["name"] == "User A"

    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
    assert unauth.json()["error"]["code"] == "HTTP_401"


def test_groups_expenses_balances_settlements_and_dashboard(client: TestClient) -> None:
    a = _register(client, "User A", "a@example.com")
    b = _register(client, "User B", "b@example.com")
    c = _register(client, "User C", "c@example.com")
    outsider = _register(client, "Outsider User", "outsider@example.com")

    a_headers = _auth_header(a["access_token"])
    b_headers = _auth_header(b["access_token"])
    c_headers = _auth_header(c["access_token"])
    outsider_headers = _auth_header(outsider["access_token"])

    # Create group
    group_res = client.post(
        "/api/v1/groups",
        json={"name": "Goa Trip"},
        headers=a_headers,
    )
    assert group_res.status_code == 201
    group_id = group_res.json()["id"]

    # Add members B and C
    for email in ("b@example.com", "c@example.com"):
        add_res = client.post(
            f"/api/v1/groups/{group_id}/members",
            json={"email": email},
            headers=a_headers,
        )
        assert add_res.status_code == 201

    # Non-members cannot view the group or add members
    assert (
        client.get(f"/api/v1/groups/{group_id}", headers=outsider_headers).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/groups/{group_id}/members",
            json={"email": "outsider@example.com"},
            headers=outsider_headers,
        ).status_code
        == 403
    )

    # Equal split: 150000 paise paid by A, split among A, B, and C (50000 each)
    exp1 = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "title": "Dinner at Beach Cafe",
            "amount_paise": 150000,
            "paid_by_id": a["user"]["id"],
            "category": "food",
            "split_type": "equal",
            "participant_ids": [
                a["user"]["id"],
                b["user"]["id"],
                c["user"]["id"],
            ],
        },
        headers=a_headers,
    )
    assert exp1.status_code == 201
    assert sum(s["share_paise"] for s in exp1.json()["splits"]) == 150000

    # Custom split: 60000 paise paid by B (A owes 40000, C owes 20000)
    exp2 = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "title": "Cab Booking",
            "amount_paise": 60000,
            "paid_by_id": b["user"]["id"],
            "category": "transport",
            "split_type": "custom",
            "splits": [
                {"user_id": a["user"]["id"], "share_paise": 40000},
                {"user_id": c["user"]["id"], "share_paise": 20000},
            ],
        },
        headers=b_headers,
    )
    assert exp2.status_code == 201

    # Invalid custom split sum is rejected
    bad_exp = client.post(
        f"/api/v1/groups/{group_id}/expenses",
        json={
            "title": "Invalid Split",
            "amount_paise": 10000,
            "split_type": "custom",
            "splits": [
                {"user_id": a["user"]["id"], "share_paise": 5000},
                {"user_id": b["user"]["id"], "share_paise": 4000},
            ],
        },
        headers=a_headers,
    )
    assert bad_exp.status_code == 400

    # Net balances: A = +60000, B = +10000, C = -70000
    bal_res = client.get(f"/api/v1/groups/{group_id}/balances", headers=a_headers)
    assert bal_res.status_code == 200
    balances = {bal["user_id"]: bal["net_balance_paise"] for bal in bal_res.json()["balances"]}
    assert balances[a["user"]["id"]] == 60000
    assert balances[b["user"]["id"]] == 10000
    assert balances[c["user"]["id"]] == -70000

    # Suggested transfers: C -> A (60000), C -> B (10000)
    settle_list = client.get(
        f"/api/v1/groups/{group_id}/settlements", headers=c_headers
    )
    assert settle_list.status_code == 200
    suggestions = settle_list.json()["suggested_transfers"]
    assert len(suggestions) == 2
    assert {(s["to_user_id"], s["amount_paise"]) for s in suggestions} == {
        (a["user"]["id"], 60000),
        (b["user"]["id"], 10000),
    }

    # C reports payment of 60000 paise to A
    report_res = client.post(
        f"/api/v1/groups/{group_id}/settlements",
        json={"to_user_id": a["user"]["id"], "amount_paise": 60000},
        headers=c_headers,
    )
    assert report_res.status_code == 201
    settlement_id = report_res.json()["id"]
    assert report_res.json()["status"] == "reported"

    # Payer (C) and unrelated member (B) cannot confirm; only receiver (A) can
    assert (
        client.post(
            f"/api/v1/settlements/{settlement_id}/confirm", headers=c_headers
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/settlements/{settlement_id}/confirm", headers=b_headers
        ).status_code
        == 403
    )

    # Receiver (A) confirms settlement
    confirm_res = client.post(
        f"/api/v1/settlements/{settlement_id}/confirm", headers=a_headers
    )
    assert confirm_res.status_code == 200
    assert confirm_res.json()["status"] == "confirmed"
    assert confirm_res.json()["confirmed_at"] is not None

    # Balances after confirmation: A = 0, B = +10000, C = -10000
    updated_bal = client.get(f"/api/v1/groups/{group_id}/balances", headers=a_headers)
    updated_map = {
        bal["user_id"]: bal["net_balance_paise"]
        for bal in updated_bal.json()["balances"]
    }
    assert updated_map[a["user"]["id"]] == 0
    assert updated_map[b["user"]["id"]] == 10000
    assert updated_map[c["user"]["id"]] == -10000

    # Dashboard & settlements overview (actual total paid = expenses + paid - received)
    dash_a = client.get("/api/v1/dashboard", headers=a_headers)
    assert dash_a.status_code == 200
    dash = dash_a.json()
    assert dash["active_groups_count"] == 1
    assert dash["total_paid_paise"] == 90000
    assert dash["net_balance_paise"] == 0
    assert len(dash["recent_activities"]) == 2

    overview_c = client.get("/api/v1/settlements", headers=c_headers)
    assert overview_c.status_code == 200
    assert overview_c.json()["you_owe_paise"] == 10000
    assert overview_c.json()["you_are_owed_paise"] == 0

    dash_c = client.get("/api/v1/dashboard", headers=c_headers)
    assert dash_c.status_code == 200
    assert dash_c.json()["total_paid_paise"] == 60000


def test_leave_group_and_admin_remove_member(client: TestClient) -> None:
    a = _register(client, "User A", "a@example.com")
    b = _register(client, "User B", "b@example.com")
    c = _register(client, "User C", "c@example.com")

    a_headers = _auth_header(a["access_token"])
    b_headers = _auth_header(b["access_token"])
    c_headers = _auth_header(c["access_token"])

    # Admin A creates group and adds B and C
    group_res = client.post("/api/v1/groups", json={"name": "Trip"}, headers=a_headers)
    assert group_res.status_code == 201
    assert group_res.json()["is_admin"] is True
    group_id = group_res.json()["id"]

    for email in ("b@example.com", "c@example.com"):
        assert (
            client.post(
                f"/api/v1/groups/{group_id}/members",
                json={"email": email},
                headers=a_headers,
            ).status_code
            == 201
        )

    # Expense: 10000 paise paid by A, split equally between A and B (5000 each); C has 0 balance
    assert (
        client.post(
            f"/api/v1/groups/{group_id}/expenses",
            json={
                "title": "Snacks",
                "amount_paise": 10000,
                "paid_by_id": a["user"]["id"],
                "split_type": "equal",
                "participant_ids": [a["user"]["id"], b["user"]["id"]],
            },
            headers=a_headers,
        ).status_code
        == 201
    )

    # B has unsettled dues (-5000), so B cannot leave
    leave_blocked = client.post(
        f"/api/v1/groups/{group_id}/leave", headers=b_headers
    )
    assert leave_blocked.status_code == 400
    assert "clear" in leave_blocked.json()["error"]["message"].lower()

    # Non-admin B cannot remove C
    assert (
        client.delete(
            f"/api/v1/groups/{group_id}/members/{c['user']['id']}",
            headers=b_headers,
        ).status_code
        == 403
    )

    # Admin A cannot remove B while B has unsettled dues
    assert (
        client.delete(
            f"/api/v1/groups/{group_id}/members/{b['user']['id']}",
            headers=a_headers,
        ).status_code
        == 400
    )

    # B reports 5000 to A -> still blocked from leaving until A confirms
    rep = client.post(
        f"/api/v1/groups/{group_id}/settlements",
        json={"to_user_id": a["user"]["id"], "amount_paise": 5000},
        headers=b_headers,
    )
    assert rep.status_code == 201
    settlement_id = rep.json()["id"]
    assert (
        client.post(f"/api/v1/groups/{group_id}/leave", headers=b_headers).status_code
        == 400
    )

    # A confirms B's payment -> B's dues are now clear, so B can leave
    assert (
        client.post(
            f"/api/v1/settlements/{settlement_id}/confirm", headers=a_headers
        ).status_code
        == 200
    )
    leave_ok = client.post(f"/api/v1/groups/{group_id}/leave", headers=b_headers)
    assert leave_ok.status_code == 200
    assert (
        client.get(f"/api/v1/groups/{group_id}", headers=b_headers).status_code == 403
    )

    # Admin A can remove C (who has 0 dues)
    remove_ok = client.delete(
        f"/api/v1/groups/{group_id}/members/{c['user']['id']}",
        headers=a_headers,
    )
    assert remove_ok.status_code == 200
    assert (
        client.get(f"/api/v1/groups/{group_id}", headers=c_headers).status_code == 403
    )

    # A is the last member with 0 balance -> A can leave (group deleted cleanly)
    assert (
        client.post(f"/api/v1/groups/{group_id}/leave", headers=a_headers).status_code
        == 200
    )
    assert client.get("/api/v1/groups", headers=a_headers).json() == []
