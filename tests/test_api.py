"""Your API's contract. These fail until you build the endpoints in src/main.py.

Run:  python -m pytest -q
"""
import pytest

from config import RECORDS, REPORTS, THINGS

T, KEY, DATE, AMT, STATUS = RECORDS["table"], RECORDS["key"], RECORDS["date"], RECORDS["amount"], RECORDS["status"]


def ok(r):
    """Fail with a clear message instead of a confusing error."""
    assert r.status_code != 501, "Not built yet: fill in this endpoint in src/main.py"
    assert r.status_code == 200, r.text
    return r.json()


def new_body(frames, **changes):
    """A valid new record, made from an existing one."""
    row = frames["records"].iloc[0].to_dict()
    row.pop(KEY)
    row = {k: (v.item() if hasattr(v, "item") else v) for k, v in row.items()}
    row.update({DATE: "2026-12-11", STATUS: RECORDS["statuses"][0]})
    row.update(changes)
    return row


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_list_with_limit_newest_first(client):
    rows = ok(client.get(f"/{T}", params={"limit": 5}))
    assert len(rows) == 5
    dates = [x[DATE] for x in rows]
    assert dates == sorted(dates, reverse=True)


def test_list_filters_by_status(client, frames):
    status = REPORTS["attention"]["statuses"][0]
    rows = ok(client.get(f"/{T}", params={"status": status, "limit": 5000}))
    assert len(rows) == (frames["records"][STATUS] == status).sum()
    assert all(x[STATUS] == status for x in rows)


def test_get_one(client, frames):
    want = frames["records"].iloc[10]
    got = ok(client.get(f"/{T}/{want[KEY]}"))
    for col in (KEY, RECORDS["person"], RECORDS["thing"], DATE, STATUS):
        assert str(got[col]) == str(want[col])
    assert float(got[AMT]) == pytest.approx(float(want[AMT]))


def test_get_missing_is_404(client):
    assert client.get(f"/{T}/NOPE-1").status_code == 404


def test_create(client, frames):
    r = client.post(f"/{T}", json=new_body(frames))
    assert r.status_code == 201, r.text
    new_id = r.json()[KEY]
    assert new_id not in set(frames["records"][KEY])
    assert client.get(f"/{T}/{new_id}").status_code == 200


def test_create_with_unknown_person_is_400(client, frames):
    r = client.post(f"/{T}", json=new_body(frames, **{RECORDS["person"]: "NOPE"}))
    assert r.status_code == 400


def test_create_with_negative_amount_is_422(client, frames):
    r = client.post(f"/{T}", json=new_body(frames, **{AMT: -5}))
    assert r.status_code == 422


def test_update_status(client, frames):
    rid = frames["records"][KEY].iloc[3]
    new = RECORDS["statuses"][-1]
    r = client.patch(f"/{T}/{rid}", json={STATUS: new})
    assert r.status_code == 200, r.text
    assert ok(client.get(f"/{T}/{rid}"))[STATUS] == new


def test_update_with_unknown_status_is_422(client, frames):
    rid = frames["records"][KEY].iloc[3]
    assert client.patch(f"/{T}/{rid}", json={STATUS: "banana"}).status_code == 422


def test_delete(client, frames):
    rid = frames["records"][KEY].iloc[5]
    assert client.delete(f"/{T}/{rid}").status_code == 204
    assert client.get(f"/{T}/{rid}").status_code == 404
    assert client.delete(f"/{T}/{rid}").status_code == 404


def test_report_daily(client, frames):
    want = frames["records"].groupby(DATE)[AMT].agg(["count", "sum"]).reset_index().sort_values(DATE)
    got = ok(client.get("/reports/daily"))
    assert [x["date"] for x in got] == list(want[DATE])
    assert [x["count"] for x in got] == list(want["count"])
    assert [float(x["total"]) for x in got] == pytest.approx(list(want["sum"].astype(float)))


def test_report_top(client, frames):
    rank_by = REPORTS["top"]["rank_by"]
    g = frames["records"].groupby(RECORDS["thing"])[AMT].agg(count="count", total="sum").reset_index()
    g = g.sort_values([rank_by, RECORDS["thing"]], ascending=[False, True]).head(5)
    names = dict(zip(frames["things"][THINGS["key"]], frames["things"]["name"]))
    got = ok(client.get("/reports/top", params={"limit": 5}))
    assert [x["id"] for x in got] == list(g[RECORDS["thing"]])
    assert [x["name"] for x in got] == [names[i] for i in g[RECORDS["thing"]]]
    assert [x["count"] for x in got] == list(g["count"])
    assert [float(x["total"]) for x in got] == pytest.approx(list(g["total"].astype(float)))


def test_report_attention(client, frames):
    r = frames["records"]
    want = r[r[STATUS].isin(REPORTS["attention"]["statuses"])].sort_values([DATE, KEY])
    got = ok(client.get("/reports/attention"))
    assert [x[KEY] for x in got] == list(want[KEY])
