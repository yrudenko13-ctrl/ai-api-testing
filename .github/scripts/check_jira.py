"""Count matching Jira issues and expose the Newman gate to GitHub Actions."""

import base64
import http.client
import json
import os
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

JQL = 'project = KAN AND labels = "api-testing" AND status = "Ready for QA"'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Keep the Authorization header on the configured Jira origin.
        return None


def count_issues(base_url, email, token):
    url = urlsplit(base_url)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.path not in ("", "/")
        or url.query
        or url.fragment
        or not email
        or not token
    ):
        raise ValueError("Invalid Jira configuration")

    credentials = base64.b64encode(f"{email}:{token}".encode()).decode("ascii")
    opener = build_opener(NoRedirect())
    payload = {"jql": JQL, "maxResults": 100, "fields": ["key"]}
    count = 0
    seen_tokens = set()

    while True:
        request = Request(
            base_url.rstrip("/") + "/rest/api/3/search/jql",
            data=json.dumps(payload).encode(),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Basic {credentials}",
            },
            method="POST",
        )
        with opener.open(request, timeout=20) as response:
            if response.status != 200:
                raise ValueError("Unexpected Jira response status")
            page = json.load(response)

        if not isinstance(page, dict) or not isinstance(page.get("issues"), list):
            raise ValueError("Invalid Jira search response")
        count += len(page["issues"])
        next_token = page.get("nextPageToken")
        if not next_token:
            if page.get("isLast") is False:
                raise ValueError("Missing Jira pagination token")
            return count
        if not isinstance(next_token, str) or next_token in seen_tokens:
            raise ValueError("Invalid Jira pagination token")
        seen_tokens.add(next_token)
        payload["nextPageToken"] = next_token


def main():
    try:
        count = count_issues(
            os.environ["JIRA_BASE_URL"],
            os.environ["JIRA_EMAIL"],
            os.environ["JIRA_API_TOKEN"],
        )
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"run_regression={str(count > 0).lower()}\n")
    except (KeyError, ValueError, OSError, http.client.HTTPException):
        return 1

    print(f"Jira issues: {count}. Decision: {'Run' if count else 'Skip'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
