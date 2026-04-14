"""
check_groq_keys_12.py
Rechecks GROQ_API_KEY_1 and GROQ_API_KEY_4 which returned 413.
Uses a smaller prompt — relies on current TPD exhaustion to trigger 429.
"""

import os
import re
import httpx
from dotenv import load_dotenv

load_dotenv()

KEYS_TO_RECHECK = {
    "GROQ_API_KEY_1": os.getenv("GROQ_API_KEY_1"),
    "GROQ_API_KEY_2": os.getenv("GROQ_API_KEY_2"),
    "GROQ_API_KEY_3": os.getenv("GROQ_API_KEY_4"),
    "GROQ_API_KEY_4": os.getenv("GROQ_API_KEY_4"),
}

# Small prompt — relies on TPD being exhausted (which it is) to trigger 429
SMALL_PROMPT = "Say hello."


def get_org_id(name: str, key: str) -> dict:
    if not key:
        return {"key": name, "status": "MISSING", "org_id": None}

    try:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": SMALL_PROMPT}],
                "max_tokens": 10,
            },
            timeout=20,
        )

        data = resp.json()
        msg = data.get("error", {}).get("message", "")

        if resp.status_code == 429:
            match = re.search(r"organization\s+`?(org_[a-z0-9]+)`?", msg)
            org_id = match.group(1) if match else "NOT_FOUND"
            return {
                "key": name,
                "key_preview": f"{key[:8]}...{key[-4:]}",
                "status": "429 (org extracted)",
                "org_id": org_id,
                "raw_error": msg[:150],
            }

        elif resp.status_code == 200:
            return {
                "key": name,
                "key_preview": f"{key[:8]}...{key[-4:]}",
                "status": "200 OK — quota still available, can't extract org via 429",
                "org_id": "UNKNOWN",
            }

        else:
            return {
                "key": name,
                "key_preview": f"{key[:8]}...{key[-4:]}",
                "status": f"HTTP {resp.status_code}",
                "org_id": None,
                "raw": str(data)[:200],
            }

    except Exception as e:
        return {"key": name, "status": f"ERROR: {e}", "org_id": None}


if __name__ == "__main__":
    print("=" * 60)
    print("RECHECK — GROQ_API_KEY_1 and GROQ_API_KEY_4")
    print("=" * 60)

    KNOWN_ORGS = {
        "GROQ_API_KEY_2": "org_01kmtdk6szer6sce7a484nzyp5",
        "GROQ_API_KEY_3": "org_01kmxkkwvgf46r6dr2jqsnyyff",
    }

    all_orgs = {}
    for name, key in KEYS_TO_RECHECK.items():
        print(f"\n🔑 Checking {name}...")
        result = get_org_id(name, key)
        print(f"   Key     : {result.get('key_preview', 'N/A')}")
        print(f"   Status  : {result['status']}")
        print(f"   Org ID  : {result.get('org_id', 'N/A')}")
        if result.get("raw_error"):
            print(f"   Message : {result['raw_error']}")
        if result.get("org_id") and result["org_id"] not in ("UNKNOWN", "NOT_FOUND", None):
            all_orgs[name] = result["org_id"]

    print("\n" + "=" * 60)
    print("FULL PICTURE (all 4 keys)")
    print("=" * 60)

    all_orgs.update(KNOWN_ORGS)

    org_to_keys = {}
    for key_name, org in all_orgs.items():
        org_to_keys.setdefault(org, []).append(key_name)

    for org, keys in org_to_keys.items():
        tag = "⚠️  SHARED" if len(keys) > 1 else "✅ UNIQUE"
        print(f"\n{tag}  Org: {org}")
        for k in keys:
            print(f"       └─ {k}")

    unique_orgs = len(org_to_keys)
    print(f"\nTotal unique orgs : {unique_orgs}")
    print(f"Effective TPD     : {unique_orgs} × 100k = {unique_orgs * 100}k tokens/day")