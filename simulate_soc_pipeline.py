import json
import requests

RISK_API_URL = "http://127.0.0.1:8000/batch-score"

def fetch_aggregated_siem_telemetry() -> list[dict]:
    return [
        {
            "user": "alice@corp.local",
            "host_id": "CS-FALCON-HOST-101",
            "okta_user_id": "00u1alice001",
            "anomaly_rate": 0.0,
            "max_failed": 1,
            "mean_failed": 0.25,
            "max_data_mb": 22.0,
            "off_hours_logins": 0,
            "fail_burst": 0,
            "exfil_signal": 0,
        },
        {
            "user": "bob@corp.local",
            "host_id": "CS-FALCON-HOST-102",
            "okta_user_id": "00u1bob002",
            "anomaly_rate": 0.25,
            "max_failed": 4,
            "mean_failed": 1.5,
            "max_data_mb": 110.0,
            "off_hours_logins": 1,
            "fail_burst": 0,
            "exfil_signal": 0,
        },
        {
            "user": "dave@corp.local",
            "host_id": "CS-FALCON-HOST-999",
            "okta_user_id": "00u1dave999",
            "anomaly_rate": 0.75,
            "max_failed": 20,
            "mean_failed": 14.0,
            "max_data_mb": 1200.0,
            "off_hours_logins": 3,
            "fail_burst": 1,
            "exfil_signal": 1,
        },
    ]

def iam_revoke_sessions_and_force_mfa(user: str, okta_user_id: str, reasons: list[dict]):
    print(f"  [IAM ACTION -> Okta/Entra] DELETE /api/v1/users/{okta_user_id}/sessions")
    print(f"      -> Revoked all OAuth/SSO tokens & enforced step-up MFA for {user}")
    print(f"      -> Audit Reason: {reasons[0]['feature']} (SHAP: {reasons[0]['shap']:+.4f})")

def crowdstrike_contain_host(user: str, host_id: str, reasons: list[dict]):
    print(f"  [EDR ACTION -> CrowdStrike] POST /devices/entities/devices-actions/v2?action_name=contain")
    print(f"      -> Network-isolated endpoint {host_id} belonging to {user}")
    print(f"      -> Triggered by SHAP: {reasons[0]['feature']} ({reasons[0]['shap']:+.4f})")

def siem_push_alert_ticket(user: str, risk_prob: float, reasons: list[dict], severity: str):
    alert_payload = {
        "source": "ai-risk-scoring-api",
        "severity": severity,
        "user": user,
        "risk_probability": risk_prob,
        "top_shap_reasons": reasons,
    }
    print(f"  [SIEM ALERT -> Splunk/Sentinel HEC] Created {severity} incident:")
    print(f"      {json.dumps(alert_payload)}")

def run_soar_pipeline():
    print("=== [1] SIEM: Fetching 15-min aggregated user telemetry ===")
    raw_batch = fetch_aggregated_siem_telemetry()
    user_metadata = {u["user"]: u for u in raw_batch}

    api_payload = {
        "users": [
            {k: v for k, v in u.items() if k not in ("host_id", "okta_user_id")}
            for u in raw_batch
        ]
    }

    print(f"=== [2] AI RISK API: Sending {len(api_payload['users'])} accounts to {RISK_API_URL} ===")
    response = requests.post(RISK_API_URL, json=api_payload, timeout=5)
    response.raise_for_status()
    ranked_results = response.json()["results"]

    print("\n=== [3] SOAR DECISION ENGINE: Executing Automated Playbooks ===")
    for rank, result in enumerate(ranked_results, start=1):
        user = result["user"]
        prob = result["risk_prob"]
        reasons = result["top_contributors"]
        meta = user_metadata[user]

        print(f"\nRank #{rank} | User: {user} | Risk Score: {prob:.1%}")

        if prob >= 0.85:
            siem_push_alert_ticket(user, prob, reasons, severity="CRITICAL")
            iam_revoke_sessions_and_force_mfa(user, meta["okta_user_id"], reasons)
            if meta["exfil_signal"] == 1:
                crowdstrike_contain_host(user, meta["host_id"], reasons)
        elif prob >= 0.40:
            siem_push_alert_ticket(user, prob, reasons, severity="MEDIUM")
            print("  [PLAYBOOK] Queued for Tier-1 SOC Analyst review.")
        else:
            print("  [PLAYBOOK] Benign activity. No action required.")

if __name__ == "__main__":
    run_soar_pipeline()
