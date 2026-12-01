#!/usr/bin/env python3
"""Refresh the stats card values from the GitHub API, keeping its saved layout."""

import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET


NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
USER = "aidangarske"
CARD = Path("assets/github-stats.svg")
LANGUAGES = Path("assets/top-languages.svg")


def gh(*args):
    response = subprocess.run(["gh", "api", *args], capture_output=True, text=True,
                              check=True, timeout=60)
    return json.loads(response.stdout)


def search(kind, query):
    data = gh("search/" + kind, "-X", "GET", "-f", "q=" + query, "-f", "per_page=1")
    if data.get("incomplete_results"):
        raise ValueError("GitHub returned incomplete totals for " + query)
    return data["total_count"]


def stars():
    pages = gh("users/%s/repos" % USER, "--paginate", "--slurp", "-X", "GET",
               "-f", "type=owner", "-f", "per_page=100")
    return sum(repo["stargazers_count"] for page in pages for repo in page)


def contributed_to():
    query = ('query{user(login:"%s"){repositoriesContributedTo(first:1,'
             "contributionTypes:[COMMIT,ISSUE,PULL_REQUEST,REPOSITORY]){totalCount}}}" % USER)
    return gh("graphql", "-f", "query=" + query)["data"]["user"]["repositoriesContributedTo"]["totalCount"]


def career_commits(path=LANGUAGES):
    # Commit search sees only public repos; the languages card counts private history too.
    node = ET.parse(path).getroot().find(".//{%s}metadata[@id='language-data']" % NS)
    if node is None or not node.text:
        raise ValueError("Languages card has no commit totals")
    return int(json.loads(node.text)["career_commits"])


def fetch():
    return {
        "stars": stars(),
        "commits": career_commits(),
        "prs": search("issues", "author:%s type:pr is:public" % USER),
        "prs-merged": search("issues", "author:%s type:pr is:merged is:public" % USER),
        "prs-reviewed": search("issues", "reviewed-by:%s -author:%s type:pr is:public" % (USER, USER)),
        "issues": search("issues", "author:%s type:issue is:public" % USER),
        "contribs": contributed_to(),
    }


def short(value):
    if value < 1000:
        return str(value)
    return ("%.1f" % (value / 1000)).rstrip("0").rstrip(".") + "k"


def apply(root, stats):
    for key, value in stats.items():
        node = root.find(".//{%s}text[@data-testid='%s']" % (NS, key))
        if node is None:
            raise ValueError("Stats card has no %s row" % key)
        node.text = "{:,}".format(value) if key.startswith("prs-") else short(value)
    metadata = root.find("{%s}metadata" % NS)
    if metadata is None:
        metadata = ET.SubElement(root, "{%s}metadata" % NS)
    metadata.set("id", "github-api-stats")
    metadata.text = json.dumps({"source": "GitHub APIs (public activity); commits from authored public and private history", **stats})


def main():
    root = ET.parse(CARD).getroot()
    stats = fetch()
    apply(root, stats)
    svg = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    CARD.write_bytes(b"\n".join(line.rstrip() for line in svg.splitlines()) + b"\n")
    print("Refreshed stats card: %s" % json.dumps(stats))


if __name__ == "__main__":
    main()
