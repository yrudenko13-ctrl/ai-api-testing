"""Gate Newman on Jira matches and complete KAN-4 after a successful run."""

import base64
import http.client
import json
import os
import sys
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ISSUE_KEY = "KAN-4"
JQL = 'project = KAN AND labels = "api-testing" AND status = "Ready for QA"'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Keep the Authorization header on the configured Jira origin.
        return None


def jira_client(base_url, email, token):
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

    def request_json(method, path, payload=None, expected_status=200):
        request = Request(
            base_url.rstrip("/") + "/rest/api/3" + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Basic {credentials}",
            },
            method=method,
        )
        with opener.open(request, timeout=20) as response:
            if response.status != expected_status:
                raise ValueError("Unexpected Jira response status")
            return json.load(response) if expected_status != 204 else None

    return request_json


def search_issues(request_json):
    payload = {"jql": JQL, "maxResults": 100, "fields": ["key"]}
    count = 0
    target_matched = False
    seen_tokens = set()

    while True:
        page = request_json("POST", "/search/jql", payload)

        if not isinstance(page, dict) or not isinstance(page.get("issues"), list):
            raise ValueError("Invalid Jira search response")
        issues = page["issues"]
        if any(not isinstance(issue, dict) for issue in issues):
            raise ValueError("Invalid Jira issue")
        count += len(issues)
        target_matched |= any(issue.get("key") == ISSUE_KEY for issue in issues)
        next_token = page.get("nextPageToken")
        if not next_token:
            if page.get("isLast") is False:
                raise ValueError("Missing Jira pagination token")
            return count, target_matched
        if not isinstance(next_token, str) or next_token in seen_tokens:
            raise ValueError("Invalid Jira pagination token")
        seen_tokens.add(next_token)
        payload["nextPageToken"] = next_token


def target_is_ready(request_json):
    fields = request_json("GET", f"/issue/{ISSUE_KEY}?fields=status,labels")["fields"]
    status = fields["status"]["name"]
    labels = fields["labels"]
    if not isinstance(status, str) or not isinstance(labels, list):
        raise ValueError("Invalid Jira issue fields")
    return status == "Ready for QA" and "api-testing" in labels


def complete_issue(request_json):
    if not target_is_ready(request_json):
        return False

    path = f"/issue/{ISSUE_KEY}"
    transitions = request_json("GET", path + "/transitions")["transitions"]
    if not isinstance(transitions, list):
        raise ValueError("Invalid Jira transitions")
    done = [
        transition["id"]
        for transition in transitions
        if transition["to"]["name"] == "Done"
    ]
    if len(done) != 1 or not isinstance(done[0], str) or not done[0]:
        raise ValueError("Expected one available Done transition")

    request_json("POST", path + "/transitions", {"transition": {"id": done[0]}}, 204)
    return True


def main():
    try:
        request_json = jira_client(
            os.environ["JIRA_BASE_URL"],
            os.environ["JIRA_EMAIL"],
            os.environ["JIRA_API_TOKEN"],
        )
        if sys.argv[1:] == ["--complete"]:
            transitioned = complete_issue(request_json)
            print("KAN-4 moved to Done." if transitioned else "KAN-4 transition skipped.")
            return 0

        if sys.argv[1:] == ["--event"]:
            target_matched = target_is_ready(request_json)
            count = int(target_matched)
        else:
            count, target_matched = search_issues(request_json)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"run_regression={str(count > 0).lower()}\n")
            output.write(f"target_matched={str(target_matched).lower()}\n")
    except (KeyError, TypeError, ValueError, OSError, http.client.HTTPException):
        if sys.argv[1:] == ["--complete"]:
            print("KAN-4 transition could not be completed.", file=sys.stderr)
        return 1

    print(f"Jira issues: {count}. Decision: {'Run' if count else 'Skip'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
