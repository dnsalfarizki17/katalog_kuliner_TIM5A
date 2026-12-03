import requests
print(requests.post("http://127.0.0.1:8765/add", json={"probe": 1}, timeout=5).text)
