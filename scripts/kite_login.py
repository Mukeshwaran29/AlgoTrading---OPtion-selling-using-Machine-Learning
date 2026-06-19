"""Exchange request_token for access_token and save to .env"""
from kiteconnect import KiteConnect
import sys
from pathlib import Path

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent))

API_KEY = "gr9wcvp2b5289c9t"
API_SECRET = "f97xfmjivx94sviak4f8ea7zu9va9n8s"
REQUEST_TOKEN = "hDo2nKHVwH1W5OL91UOginYlMx7zttP2"

k = KiteConnect(api_key=API_KEY)
data = k.generate_session(REQUEST_TOKEN, API_SECRET)
access_token = data.get("access_token", "")
user_id = data.get("user_id", "")

print(f"Access Token: {access_token}")
print(f"User ID: {user_id}")

# Save to .env
env_path = Path(__file__).parent.parent / ".env"
content = env_path.read_text()

# Update access token
for line in content.splitlines():
    if line.startswith("KITE_ACCESS_TOKEN="):
        content = content.replace(line, f"KITE_ACCESS_TOKEN={access_token}")
        break
else:
    content += f"\nKITE_ACCESS_TOKEN={access_token}\n"

# Update user ID
for line in content.splitlines():
    if line.startswith("KITE_USER_ID="):
        content = content.replace(line, f"KITE_USER_ID={user_id}")
        break
else:
    content += f"KITE_USER_ID={user_id}\n"

env_path.write_text(content)
print(f"\nSaved to .env: KITE_ACCESS_TOKEN={access_token}")
print("Login successful!")
