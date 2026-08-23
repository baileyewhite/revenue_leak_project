import csv
import json
from datetime import date, timedelta

import pandas as pd

import config
import run_history
from workflow import run_revenue_leak_analysis


def redirect_output_to_tmp(tmp_path, monkeypatch):
    output_dir = tmp_path / "output"
    runs_dir = output_dir / "runs"

    output_dir.mkdir()
    runs_dir.mkdir()

    monkeypatch.setattr(config, "OUTPUT_DIR", output_dir)
    monkeypatch.setattr(config, "RUNS_DIR", runs_dir, raising=False)

    monkeypatch.setattr(run_history.config, "OUTPUT_DIR", output_dir)
    monkeypatch.setattr(run_history.config, "RUNS_DIR", runs_dir, raising=False)

    return output_dir


def write_claim_csv(path, rows):
    fieldnames = [
        "patient_id",
        "claim_id",
        "service_date",
        "patient_balance",
        "insurance_balance",
        "total_balance",
        "claim_status",
        "payer",
        "provider",
        "procedure_code_description",
    ]

    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

def test_patient_overdue_days_rule_changes_flagged_claims(tmp_path, monkeypatch):
    redirect_output_to_tmp(tmp_path, monkeypatch)

    input_path = tmp_path / "claims.csv"

    service_date = date.today() - timedelta(days=90)

    write_claim_csv(
        input_path,
        [
            {
                "patient_id": "P1",
                "claim_id": "C1",
                "service_date": service_date.isoformat(),
                "patient_balance": "250.00",
                "insurance_balance": "0.00",
                "total_balance": "250.00",
                "claim_status": "patient_due",
                "payer": "Delta Dental",
                "provider": "Dr. Smith",
                "procedure_code_description": "Cleaning",
            }
        ],
    )

    default_results = run_revenue_leak_analysis(
        input_path=input_path,
        rules={
            "patient_overdue_days": 60,
        },
    )

    strict_results = run_revenue_leak_analysis(
        input_path=input_path,
        rules={
            "patient_overdue_days": 120,
        },
    )

    assert default_results["success"] is True
    assert strict_results["success"] is True

    assert int(default_results["total_claims_flagged"]) == 1
    assert int(strict_results["total_claims_flagged"]) == 0

def test_large_balance_threshold_updates_summary_wording(tmp_path, monkeypatch):
    redirect_output_to_tmp(tmp_path, monkeypatch)

    input_path = tmp_path / "claims.csv"

    service_date = date.today() - timedelta(days=10)

    write_claim_csv(
        input_path,
        [
            {
                "patient_id": "P2",
                "claim_id": "C2",
                "service_date": service_date.isoformat(),
                "patient_balance": "0.00",
                "insurance_balance": "800.00",
                "total_balance": "800.00",
                "claim_status": "patient_due",
                "payer": "Aetna",
                "provider": "Dr. Jones",
                "procedure_code_description": "Crown",
            }
        ],
    )

    results = run_revenue_leak_analysis(
        input_path=input_path,
        rules={
            "large_balance_threshold": 750.00,
        },
    )

    assert results["success"] is True

    summary_text = "\n".join(results["summary_lines"])

    assert "Outstanding total balances over $750.00" in summary_text
    assert int(results["total_claims_flagged"]) == 1

def test_custom_risk_thresholds_change_risk_level(tmp_path, monkeypatch):
    redirect_output_to_tmp(tmp_path, monkeypatch)

    input_path = tmp_path / "claims.csv"

    service_date = date.today() - timedelta(days=10)

    write_claim_csv(
        input_path,
        [
            {
                "patient_id": "P3",
                "claim_id": "C3",
                "service_date": service_date.isoformat(),
                "patient_balance": "0.00",
                "insurance_balance": "800.00",
                "total_balance": "800.00",
                "claim_status": "patient_due",
                "payer": "Cigna",
                "provider": "Dr. Lee",
                "procedure_code_description": "Filling",
            }
        ],
    )

    results = run_revenue_leak_analysis(
        input_path=input_path,
        rules={
            "large_balance_threshold": 100.00,
            "high_balance_threshold": 700.00,
            "critical_balance_threshold": 5000.00,
            "high_days_past": 999,
            "critical_days_past": 999,
        },
    )

    assert results["success"] is True

    combined_df = pd.read_csv(results["combined_report_path"])

    risk_levels = (
        combined_df["risk_level"]
        .fillna("")
        .astype(str)
        .str.lower()
        .tolist()
    )

    assert "high" in risk_levels

def test_run_metadata_records_custom_rules(tmp_path, monkeypatch):
    redirect_output_to_tmp(tmp_path, monkeypatch)

    input_path = tmp_path / "claims.csv"

    service_date = date.today() - timedelta(days=90)

    custom_rules = {
        "patient_overdue_days": 45,
        "large_balance_threshold": 900.00,
        "high_balance_threshold": 1200.00,
    }

    write_claim_csv(
        input_path,
        [
            {
                "patient_id": "P4",
                "claim_id": "C4",
                "service_date": service_date.isoformat(),
                "patient_balance": "300.00",
                "insurance_balance": "0.00",
                "total_balance": "300.00",
                "claim_status": "open",
                "payer": "MetLife",
                "provider": "Dr. Brown",
                "procedure_code_description": "Exam",
            }
        ],
    )

    results = run_revenue_leak_analysis(
        input_path=input_path,
        rules=custom_rules,
    )

    assert results["success"] is True

    metadata = json.loads(
        results["metadata_path"].read_text(encoding="utf-8")
    )

    assert metadata["rules_used"]["patient_overdue_days"] == 45
    assert metadata["rules_used"]["large_balance_threshold"] == 900.00
    assert metadata["rules_used"]["high_balance_threshold"] == 1200.00