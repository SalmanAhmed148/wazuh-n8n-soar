#!/var/ossec/framework/python/bin/python3
"""
Wazuh → n8n Custom Integration
Sends JSON alerts to an n8n webhook endpoint.
"""

import sys
import json
import requests
from datetime import datetime

LOG_FILE = "/var/ossec/logs/integrations-n8n.log"

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(f"{datetime.utcnow().isoformat()}Z - {msg}\n")

def main():
    try:
        # Wazuh passes: alert_file, api_key, hook_url
        alert_file = sys.argv[1]
        api_key    = sys.argv[2]
        hook_url   = sys.argv[3]

        with open(alert_file, "r") as f:
            alert = json.load(f)

        payload = {
            "source": "wazuh",
            "integration": "custom-n8n",
            "received_at": datetime.utcnow().isoformat() + "Z",
            "alert": alert
        }

        resp = requests.post(
            hook_url,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=15
        )
        resp.raise_for_status()

        log(f"SUCCESS | Status {resp.status_code} | Rule: {alert.get('rule',{}).get('id','N/A')}")
        print(json.dumps({"status": "delivered", "code": resp.status_code}))

    except Exception as e:
        log(f"ERROR | {str(e)}")
        print(json.dumps({"status": "error", "message": str(e)}))
        sys.exit(1)

if __name__ == "__main__":
    main()
