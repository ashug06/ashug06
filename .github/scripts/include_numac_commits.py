"""Add Numac's private 2026 commits to the generated stats card.

GitHub's public commit total leaves out private repositories. Numac is
private, so its default-branch commits never reach the card. This adds
those commits after the card is generated.
"""

import json
import os
import re
import urllib.request

SVG_PATH = "profile/stats.svg"
OWNER = "ashug06"
REPO = "Numac"
YEAR = 2026


def graphql(token, query):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "ashug06-readme",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"][0]["message"])
    return body["data"]


def main():
    token = os.environ["PROFILE_STATS_TOKEN"]
    data = graphql(
        token,
        f"""
        query {{
          user(login: "{OWNER}") {{
            commits: contributionsCollection(from: "{YEAR}-01-01T00:00:00Z") {{
              totalCommitContributions
            }}
          }}
          repository(owner: "{OWNER}", name: "{REPO}") {{
            defaultBranchRef {{
              target {{
                ... on Commit {{
                  history(since: "{YEAR}-01-01T00:00:00Z") {{
                    totalCount
                  }}
                }}
              }}
            }}
          }}
        }}
        """,
    )
    public_commits = data["user"]["commits"]["totalCommitContributions"]
    numac_commits = data["repository"]["defaultBranchRef"]["target"]["history"]["totalCount"]

    with open(SVG_PATH, encoding="utf-8") as handle:
        svg = handle.read()
    match = re.search(r'(data-testid="commits"[^>]*>)(\d+)(</text>)', svg)
    if not match:
        raise SystemExit("commit count not found in stats card")
    shown = int(match.group(2))
    # The generated card matches GitHub's public total. Add Numac once.
    total = shown + numac_commits if shown == public_commits else shown
    svg = svg[: match.start(2)] + str(total) + svg[match.end(2) :]
    svg = re.sub(
        r"(Total Commits\s+\(\d{4}\)\s*:\s*)\d+",
        lambda found: found.group(1) + str(total),
        svg,
        count=1,
    )
    with open(SVG_PATH, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(svg)
    print(f"public={public_commits} numac={numac_commits} shown={shown} total={total}")


if __name__ == "__main__":
    main()
