import requests

def run():
    url = "http://127.0.0.1:18789/api/v1/models"
    headers = {
        "Authorization": "Bearer 5d07d6991c9cead8a5e9508010333147d967db3aa32eeb60"
    }
    try:
        req = requests.get(url, headers=headers, timeout=5)
        print("MODELS:", req.status_code, req.text)
    except Exception as e:
        print("MODEL GET ERROR:", e)

    url_health = "http://127.0.0.1:18789/health"
    try:
        req = requests.get(url_health, headers=headers, timeout=5)
        print("HEALTH:", req.status_code, req.text)
    except Exception as e:
        print("HEALTH GET ERROR:", e)

    url_agent = "http://127.0.0.1:18789/api/v1/agent/info"
    try:
        req = requests.get(url_agent, headers=headers, timeout=5)
        print("AGENT INFO:", req.status_code, req.text)
    except Exception as e:
        print("AGENT GET ERROR:", e)

if __name__ == "__main__":
    run()
