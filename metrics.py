"""Creates metrics-en.svg and metrics-pt.svg with the numbers of my GitHub profile."""
import base64
import json
import os
import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """query($login: String!) { user(login: $login) {
  name avatarUrl(size: 64) createdAt
  followers { totalCount } following { totalCount } starredRepositories { totalCount } watching(privacy: PUBLIC) { totalCount }
  repositoriesContributedTo(privacy: PUBLIC) { totalCount }
  contributionsCollection {
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
  }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
    totalCount nodes {
      name stargazerCount forkCount
      languages(first: 10) { edges { size node { name color } } }
    }
  }
} }"""

TEXTS = {
    "en": {"joined": "On GitHub since {}", "followers": "Followers: {}", "contributed": "Contributed to {} repositories",
           "activity": "Last 12 months", "contributions": "{} contributions", "commits": "{} commits", "pulls": "{} pull requests",
           "issues": "{} issues", "community": "Community", "following": "Following {} users", "starred": "Starred {} repositories",
           "watching": "Watching {} repositories", "repositories": "{} public repositories", "stars": "{} stars", "forks": "{} forks",
           "languages": "Most used languages", "updated": "Updated on {}", "date": "%m/%d/%Y"},
    "pt": {"joined": "No GitHub desde {}", "followers": "Seguidores: {}", "contributed": "Contribuiu em {} repositórios",
           "activity": "Últimos 12 meses", "contributions": "{} contribuições", "commits": "{} commits", "pulls": "{} pull requests",
           "issues": "{} issues", "community": "Comunidade", "following": "Seguindo {} usuários", "starred": "{} repositórios favoritos",
           "watching": "Acompanhando {} repositórios", "repositories": "{} repositórios públicos", "stars": "{} estrelas", "forks": "{} forks",
           "languages": "Linguagens mais usadas", "updated": "Atualizado em {}", "date": "%d/%m/%Y"},
}
GREENS = ["#8884", "#0e4429", "#006d32", "#26a641", "#39d353"]
ICONS = json.loads((Path(__file__).parent / "icons.json").read_text())


def load(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = Request("https://api.github.com/graphql", body, {"Authorization": f"Bearer {token}"})
    answer = json.load(urlopen(request, timeout=30))
    if "errors" in answer:
        sys.exit(str(answer["errors"]))
    return answer["data"]["user"]


def languages(repositories):
    """[(name, color, part)] with the 7 biggest ones, and the part goes from 0 to 1."""
    sizes, colors = {}, {}
    for repository in repositories:
        for edge in repository["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#888"
    total = sum(sizes.values()) or 1
    biggest = sorted(sizes, key=sizes.get, reverse=True)[:7]
    return [(name, colors[name], sizes[name] / total) for name in biggest]


def draw(user, login, t, avatar):
    parts = []

    def line(x, y, icon, text, title=False):
        color, size = ("#1f6feb", 16) if title else ("#7d8590", 14)
        parts.append(f'<path transform="translate({x} {y - 13})" fill="{color}" d="{ICONS[icon]}"/>'
                     f'<text x="{x + 24}" y="{y}" fill="{color}" font-size="{size}">{escape(text)}</text>')

    activity = user["contributionsCollection"]
    repositories = [r for r in user["repositories"]["nodes"] if r["name"] != login]
    days = [day["contributionCount"] for week in activity["contributionCalendar"]["weeks"] for day in week["contributionDays"]][-14:]

    parts.append(f'<clipPath id="round"><circle cx="10" cy="14" r="10"/></clipPath>'
                 f'<image href="data:image/png;base64,{avatar}" y="4" width="20" height="20" clip-path="url(#round)"/>'
                 f'<text x="28" y="21" fill="#1f6feb" font-size="19" font-weight="600">{escape(user["name"] or login)}</text>')
    line(0, 48, "clock", t["joined"].format(user["createdAt"][:4]))
    line(0, 70, "people", t["followers"].format(user["followers"]["totalCount"]))
    for i, count in enumerate(days):
        level = 0 if count == 0 else min(4, 1 + count * 4 // (max(days) + 1))
        parts.append(f'<rect x="{240 + i * 15}" y="37" width="12" height="12" rx="2" fill="{GREENS[level]}"/>')
    line(240, 70, "repo-push", t["contributed"].format(user["repositoriesContributedTo"]["totalCount"]))

    line(0, 106, "pulse", t["activity"], True)
    line(0, 130, "code", t["contributions"].format(activity["contributionCalendar"]["totalContributions"]))
    line(0, 152, "git-commit", t["commits"].format(activity["totalCommitContributions"]))
    line(0, 174, "git-pull-request", t["pulls"].format(activity["totalPullRequestContributions"]))
    line(0, 196, "issue-opened", t["issues"].format(activity["totalIssueContributions"]))

    line(240, 106, "people", t["community"], True)
    line(240, 130, "heart", t["following"].format(user["following"]["totalCount"]))
    line(240, 152, "star", t["starred"].format(user["starredRepositories"]["totalCount"]))
    line(240, 174, "eye", t["watching"].format(user["watching"]["totalCount"]))

    line(0, 232, "repo", t["repositories"].format(len(repositories)), True)
    line(0, 256, "star", t["stars"].format(sum(r["stargazerCount"] for r in repositories)))
    line(240, 256, "repo-forked", t["forks"].format(sum(r["forkCount"] for r in repositories)))

    parts.append(f'<text x="240" y="296" text-anchor="middle" fill="#1f6feb" font-size="15">{t["languages"]}</text>')
    x = 0
    for i, (name, color, part) in enumerate(languages(repositories)):
        parts.append(f'<rect x="{x:.1f}" y="308" width="{part * 480:.1f}" height="8" fill="{color}"/>'
                     f'<circle cx="{6 + i % 4 * 120}" cy="{335 + i // 4 * 22}" r="5" fill="{color}"/>'
                     f'<text x="{18 + i % 4 * 120}" y="{340 + i // 4 * 22}" fill="#7d8590" font-size="13">{escape(name)} {part:.0%}</text>')
        x += part * 480
    updated = t["updated"].format(datetime.now(timezone.utc).strftime(t["date"]))
    parts.append(f'<text x="480" y="392" text-anchor="end" fill="#7d8590" font-size="11">{updated}</text>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 400" width="480" height="400" '
            'font-family="Segoe UI, Helvetica, Arial, sans-serif">\n' + "\n".join(parts) + "\n</svg>\n")


if __name__ == "__main__":
    login, folder = sys.argv[1], Path(sys.argv[2])
    user = load(login, os.environ["GITHUB_TOKEN"])
    avatar = base64.b64encode(urlopen(user["avatarUrl"], timeout=30).read()).decode()
    folder.mkdir(exist_ok=True)
    for language, t in TEXTS.items():
        (folder / f"metrics-{language}.svg").write_text(draw(user, login, t, avatar), encoding="utf-8")
