# save this as get_schema.py and run:  python get_schema.py
import json, os, urllib.request
from dotenv import load_dotenv

# Used this file to find out what index azure expects to try fix the error.

load_dotenv()

azure_search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT", "")
azure_index = os.getenv("AZURE_SEARCH_INDEX_NAME", "")
azure_search_key = os.getenv("AZURE_SEARCH_API_KEY", "")
azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION", "")

index_path = urllib.parse.quote(azure_index, safe="")

url  = f"{azure_search_endpoint}/indexes/{index_path}?api-version={azure_api_version}"
req  = urllib.request.Request(url, headers={"api-key": azure_api_version})
try:
    data = urllib.request.urlopen(req).read().decode()   # raw JSON text
except urllib.error.HTTPError as e:
    # ---- SEE THE REAL ERROR MESSAGE ----
    print("Status:", e.code, e.reason)
    print(e.read().decode())          # the service’s JSON error payload
    raise                              # comment-out once you’ve read it
else:
    schema = json.loads(data)                 # parsed Python dict
    print(json.dumps(schema["fields"], indent=2))  # just the fields array