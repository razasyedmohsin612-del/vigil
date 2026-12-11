from app.config import BULK_DOWNLOAD_MB
from app.rules import RULE_CAP, capped_rule_points, evaluate_rules
from app.scoring import build_score, severity_for

CLEAN = {
    "logons": 1, "after_hours_logons": 0, "unfamiliar_devices": 0,
    "unauthorized_sensitive_access": 0, "downloads_mb": 20, "external_transfer_mb": 0,
    "file_modifies": 2, "file_renames": 0, "suspicious_ext_changes": 0, "canary_hits": 0,
}


def names(findings):
    return {f.rule for f in findings}


def test_clean_day_raises_nothing():
    assert evaluate_rules(CLEAN, None) == []


def test_after_hours_logon_fires():
    assert "after_hours_logon" in names(evaluate_rules({**CLEAN, "after_hours_logons": 1}, None))


def test_bulk_download_absolute_threshold_without_baseline():
    f = evaluate_rules({**CLEAN, "downloads_mb": BULK_DOWNLOAD_MB}, None)
    assert "bulk_download" in names(f)


def test_bulk_download_zscore_with_baseline():
    base = {k: {"mean": 20.0, "std": 5.0} for k in CLEAN}
    f = evaluate_rules({**CLEAN, "downloads_mb": 60}, base)  # z = 8
    assert "bulk_download" in names(f)


def test_canary_hit_is_a_strong_signal():
    f = evaluate_rules({**CLEAN, "canary_hits": 1}, None)
    assert [x.points for x in f if x.rule == "canary_hit"] == [30]


def test_ransomware_pattern_needs_twenty_suspicious_changes():
    assert "ransomware_pattern" not in names(evaluate_rules({**CLEAN, "suspicious_ext_changes": 19}, None))
    assert "ransomware_pattern" in names(evaluate_rules({**CLEAN, "suspicious_ext_changes": 20}, None))


def test_rule_points_are_capped():
    loud = {**CLEAN, "after_hours_logons": 3, "unfamiliar_devices": 2,
            "unauthorized_sensitive_access": 9, "downloads_mb": 900, "external_transfer_mb": 300,
            "suspicious_ext_changes": 400, "file_modifies": 400, "file_renames": 200, "canary_hits": 3}
    f = evaluate_rules(loud, None)
    assert capped_rule_points(f) == RULE_CAP


def test_every_finding_has_a_human_message():
    loud = {**CLEAN, "after_hours_logons": 1, "unfamiliar_devices": 1, "canary_hits": 1}
    for finding in evaluate_rules(loud, None):
        assert finding.message and len(finding.message) > 8


def test_severity_bands():
    assert severity_for(85) == "critical"
    assert severity_for(65) == "high"
    assert severity_for(45) == "medium"
    assert severity_for(10) == "low"


def test_ml_alone_cannot_raise_an_alert():
    score = build_score(CLEAN, [], None, ml_percentile=1.0)
    assert score["risk_score"] < 60
    assert score["severity"] != "high"


def test_ml_reason_only_appears_in_top_five_percent():
    quiet = build_score(CLEAN, [], None, ml_percentile=0.5)
    loud = build_score(CLEAN, [], None, ml_percentile=0.99)
    assert not any(r["source"] == "ml" for r in quiet["reasons"])
    assert any(r["source"] == "ml" for r in loud["reasons"])
