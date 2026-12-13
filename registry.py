"""Publish a single reviewed GitHub issue request. No third-party dependencies."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

BOT = "github-actions[bot]"
IMDB = r"imdb:tt(?!0+$)[0-9]{7,12}"
BV = r"bili:BV[A-Za-z0-9]{10}"
PATTERNS = dict(movie=IMDB, series=IMDB, episode=IMDB, upload=BV,
                part=BV + r":cid:[1-9][0-9]{0,19}",
                release=r"dmm:cid:[A-Za-z0-9][A-Za-z0-9_-]{0,127}")


def parse(issue):
    prefix = "[register] "
    key = issue["title"].removeprefix(prefix)
    fields = {}
    for section in re.split(r"(?m)^### ", (issue["body"] or "").replace("\r", ""))[1:]:
        name, _, value = section.partition("\n")
        if name in fields:
            raise ValueError("Duplicate field")
        fields[name] = value.strip()
    kind = fields.get("Kind")
    if not issue["title"].startswith(prefix) or not re.fullmatch(PATTERNS.get(kind, r"(?!)"), key):
        raise ValueError("Check the title, video ID and Kind")
    parent = fields.get("Parent", "")
    if parent == "_No response_":
        parent = ""
    if kind == "episode":
        if not re.fullmatch(IMDB, parent) or parent == key:
            raise ValueError("Supply a distinct IMDb series parent")
    elif kind == "part":
        if parent != key.split(":cid:")[0]:
            raise ValueError("Supply the matching Bilibili upload parent")
    elif parent:
        raise ValueError("Only episodes and parts take a parent")
    if not re.fullmatch(r"https://[^\s]+", fields.get("Reference", "")):
        raise ValueError("Supply a public HTTPS listing in Reference")
    record = dict(version=1, key=key, kind=kind)
    if parent:
        record["parent"] = parent
    return record


def shard(key):
    h = hashlib.sha256(key.encode()).hexdigest()
    return Path("index/v1", h[:2], h[2:4] + ".json")


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate index key")
    return data


def load(path):
    data = json.loads(path.read_text(), object_pairs_hook=unique) if path.exists() else {}
    if not isinstance(data, dict) or any(
        shard(k) != path or type(n) is not int or n < 1 or
        not any(re.fullmatch(p, k) for p in PATTERNS.values())
        for k, n in data.items()
    ):
        raise ValueError("Invalid shard")
    return data


def api(endpoint, method="GET", **payload):
    cmd = ["gh", "api", "repos/" + os.environ["GITHUB_REPOSITORY"] + "/" + endpoint,
           "--method", method]
    if payload:
        cmd.extend(["--input", "-"])
    return json.loads(subprocess.check_output(cmd, input=json.dumps(payload), text=True))


def checked(issue, record):
    if ("pull_request" in issue or issue["title"] != record["key"] or
            issue["user"]["login"] != BOT or
            "canonical" not in {x["name"] for x in issue["labels"]} or
            issue["body"] != body(record)):
        raise RuntimeError("Canonical issue differs from request. Review manually.")
    return issue["number"]


def body(record):
    return "```json\n" + json.dumps(record, indent=2) + "\n```\n\nLeave your comments below."


def pending(record):
    page = 1
    while True:
        batch = api(f"issues?state=all&labels=pending-publication&per_page=100&page={page}")
        for issue in batch:
            if issue["title"] == record["key"]:
                return checked(issue, record)
        if len(batch) < 100:
            break
        page += 1
    return checked(api("issues", "POST", title=record["key"], body=body(record),
                       labels=["canonical", "pending-publication"]), record)


def publish(record, approved):
    key = record["key"]
    path = shard(key)
    for _ in range(3):
        data = load(path)
        number = data.get(key)
        if number:
            issue = api(f"issues/{number}")
            checked(issue, record)
            break
        if not approved:
            return None
        number = pending(record)
        data[key] = number
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        subprocess.run(["git", "add", "--", path], check=True)
        subprocess.run(["git", "-c", "user.name=" + BOT, "-c",
                        "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                        "commit", "-m", f"Register {key} (#{number})"], check=True)
        if subprocess.run(["git", "push", "origin", "HEAD:main"]).returncode == 0:
            issue = api(f"issues/{number}")
            break
        # Discard only the unpublished commit in this ephemeral Actions checkout.
        subprocess.run(["git", "fetch", "origin", "main"], check=True)
        subprocess.run(["git", "checkout", "--detach", "FETCH_HEAD"], check=True)
    else:
        raise RuntimeError("Publication failed. Retry the reviewed event.")
    if "pending-publication" in {x["name"] for x in issue["labels"]}:
        api(f"issues/{number}/labels/pending-publication", "DELETE")
    return number


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    request = event["issue"]
    url = f"issues/{request['number']}"
    current = api(url)
    if current["state"] != "open" or any(current[k] != request[k] for k in ("title", "body")):
        return
    approved = (event["action"] == "labeled" and event["label"]["name"] == "reviewed"
                and any(x["name"] == "reviewed" for x in current["labels"]))
    try:
        record = parse(request)
    except ValueError as exc:
        message = f"{exc}. Please edit the request and reopen it."
    else:
        number = publish(record, approved)
        if not number:
            api(url + "/comments", "POST", body="Format accepted. Awaiting maintainer review.")
            return
        message = f"Join the conversation in #{number}."
    api(url + "/comments", "POST", body=message)
    api(url, "PATCH", state="closed")


if __name__ == "__main__":
    main()
