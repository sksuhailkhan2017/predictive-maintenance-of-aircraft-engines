"""Small Elasticsearch helpers using only the standard library.

The Elasticsearch Python client is not in the Spark image, and the REST API
is simple enough for what we need: create an index, bulk load, search.
"""
import json
import os
import urllib.error
import urllib.request

ES_URL = os.environ.get("ES_URL", "http://elasticsearch:9200")
INDEX = "sdr_narratives"


def request(method, path, body=None, ndjson=False):
    """Send one request and return the parsed JSON response."""
    if body is None:
        data = None
    elif ndjson:
        data = body.encode("utf-8")
    else:
        data = json.dumps(body).encode("utf-8")
    content_type = "application/x-ndjson" if ndjson else "application/json"
    req = urllib.request.Request(f"{ES_URL}{path}", data=data, method=method,
                                 headers={"Content-Type": content_type})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            text = resp.read().decode("utf-8")
            return json.loads(text) if text else {}  # HEAD has no body
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path} failed with {err.code}: {detail[:500]}") from None


def search(body, index=INDEX):
    return request("POST", f"/{index}/_search", body)
