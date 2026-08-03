
import json
import requests

def safe_file_reader(path):
    """
    Try-wrapped execution. Should not be flagged.
    """
    try:
        with open(path, "r") as f:
            return f.read()
    except IOError:
        return ""

def process_unprotected_inputs(raw_str, url):
    """
    Risky operations without try-except blocks. Should be flagged!
    """
    # Risky file load, requests, and int casts!
    parsed_json = json.loads(raw_str)
    response = requests.get(url)
    user_id = int(parsed_json.get("id"))
    return response.status_code, user_id

# -----------------------------------------------------------------------------
# Padding comments to exceed 100 character threshold for module level chunks
# -----------------------------------------------------------------------------
