import webbrowser, os, requests

# 1. THE AMBULANCE (SIEM): 3 employees' login activity
employees = [
    {"user": "alice", "anomaly_rate": 0.0,  "max_failed": 1,  "mean_failed": 0.25, "max_data_mb": 22,   "off_hours_logins": 0, "fail_burst": 0, "exfil_signal": 0},
    {"user": "bob",   "anomaly_rate": 0.25, "max_failed": 4,  "mean_failed": 1.5,  "max_data_mb": 110,  "off_hours_logins": 1, "fail_burst": 0, "exfil_signal": 0},
    {"user": "dave",  "anomaly_rate": 0.75, "max_failed": 20, "mean_failed": 14.0, "max_data_mb": 1200, "off_hours_logins": 3, "fail_burst": 1, "exfil_signal": 1},
]

# 2. THE DOCTOR (Your AI API): Send all 3 employees to /batch-score
response = requests.post("http://127.0.0.1:8000/batch-score", json={"users": employees})
results = response.json()["results"]

# 3. THE TREATMENT (CrowdStrike + IAM): Decide what to do for each person
rows = ""
for rank, person in enumerate(results, start=1):
    name = person["user"]
    risk = person["risk_prob"] * 100
    why = f"{person['top_contributors'][0]['feature']} ({person['top_contributors'][0]['shap']:+.1f})"

    if risk >= 85:
        color = "#ffcccc"
        action = "CRITICAL: Lock account in Okta/IAM + Isolate laptop in CrowdStrike!"
    elif risk >= 40:
        color = "#fff3cd"
        action = "MEDIUM: Send ticket to SIEM for human analyst to check."
    else:
        color = "#d4edda"
        action = "SAFE: Do nothing."

    print(f"Rank #{rank} | {name.upper()} | Risk: {risk:.0f}% | Why: {why} --> {action}")
    rows += f"<tr style='background:{color}'><td>#{rank}</td><td><b>{name}</b></td><td>{risk:.0f}%</td><td>{why}</td><td>{action}</td></tr>"

# 4. SAVE AS A VISUAL WEB PAGE FOR YOUR INTERVIEW NOTES
html = f"""
<html><body style='font-family:Arial; padding:20px;'>
<h2>AI Security Live Simulation Results</h2>
<p><b>What happened:</b> SIEM sent Alice, Bob, and Dave to your AI API. Your API ranked Dave #1 and triggered CrowdStrike & IAM.</p>
<table border='1' cellpadding='10' cellspacing='0' style='width:100%; border-collapse:collapse;'>
  <tr style='background:#222; color:white;'>
    <th>Rank</th><th>User</th><th>Risk Score</th><th>Top Reason (SHAP)</th><th>Automated Action Fired</th>
  </tr>
  {rows}
</table>
</body></html>
"""

with open("easy_notes.html", "w") as f:
    f.write(html)

webbrowser.open("file:///" + os.path.abspath("easy_notes.html"))
