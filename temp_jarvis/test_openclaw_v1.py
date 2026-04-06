import requests

def run():
    url = "http://127.0.0.1:18789/v1/chat/completions"
    headers = {
        "Authorization": "Bearer 5d07d6991c9cead8a5e9508010333147d967db3aa32eeb60",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "messages": [{"role": "user", "content": "hello"}],
        "temperature": 0.7,
        "max_tokens": 4096,
        "stream": False
    }
    print("Testing /v1/chat/completions...")
    try:
        req = requests.post(url, headers=headers, json=payload, timeout=5)
        print("RESULT:", req.status_code, req.text)
    except Exception as e:
        print("ERROR:", e)

if __name__ == "__main__":
    run()
