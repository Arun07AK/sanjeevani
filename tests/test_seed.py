"""First boot on an empty database: main._ensure_fleet seeds and scores the fleet."""

import pytest

from api import main, models, rules


@pytest.fixture
def empty_db(tmp_path, monkeypatch):
    monkeypatch.setenv("SANJEEVANI_DB", str(tmp_path / "fleet.db"))


def test_first_boot_seeds_a_scored_fleet(empty_db):
    main._ensure_fleet()
    fleet = models.list_accounts()
    assert len(fleet) == 200
    for account in fleet:
        scored = rules.apply_rules(account)
        assert {k: account[k] for k in scored} == scored


def test_interrupted_seeding_leaves_no_partial_fleet(empty_db, monkeypatch):
    real = rules.apply_rules
    calls = []

    def stop_halfway(account):
        calls.append(account["id"])
        if len(calls) == 100:
            raise RuntimeError("killed mid-seed")
        return real(account)

    monkeypatch.setattr(rules, "apply_rules", stop_halfway)
    with pytest.raises(RuntimeError):
        main._ensure_fleet()
    monkeypatch.setattr(rules, "apply_rules", real)

    # The next boot must finish the job, not mistake a partial fleet for a full one.
    main._ensure_fleet()
    fleet = models.list_accounts()
    assert len(fleet) == 200
    assert all(a["blocker"] for a in fleet)
