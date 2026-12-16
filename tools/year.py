"""Redraw assets/year-light.svg and assets/year-dark.svg from the GitHub contribution calendar."""
import base64, datetime, json, os, pathlib, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
THEMES = {
    "light": dict(card="#ffffff", border="#e2e8f0", text="#64748b", levels=["#e8ebf1", "#d8b4fe", "#a855f7", "#7c3aed", "#4c1d95"]),
    "dark": dict(card="#172135", border="#334155", text="#94a3b8", levels=["#263248", "#5b3fa8", "#8b5cf6", "#b794fc", "#f0abfc"]),
}
LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  weeks { contributionDays { date weekday contributionLevel } } } } } }"""


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": login},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def draw(weeks, theme):
    step, out, month = 21, [], None
    for i, week in enumerate(weeks):
        x = 45 + i * step
        first = datetime.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != month and 0 < i < len(weeks) - 2:
            out.append(f'<text x="{x}" y="50" font-family="I" font-size="20" fill="{theme["text"]}">{first:%b}</text>')
        month = first.month
        for day in week["contributionDays"]:
            fill = theme["levels"][LEVELS.index(day["contributionLevel"])]
            out.append(f'<rect x="{x}" y="{68 + day["weekday"] * step}" width="17" height="17" rx="5" fill="{fill}"/>')
    font = base64.b64encode((ROOT / "tools/inter-months.woff2").read_bytes()).decode()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 256" role="img">'
        "<title>Contributions over the last year, one square per day</title>"
        f"<style>@font-face{{font-family:I;src:url(data:font/woff2;base64,{font})}}</style>"
        f'<rect x="1" y="1" width="1198" height="254" rx="20" fill="{theme["card"]}" stroke="{theme["border"]}" stroke-width="1.5"/>'
        + "".join(out) + "</svg>"
    )


if __name__ == "__main__":
    calendar = fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    for name, theme in THEMES.items():
        (ROOT / f"assets/year-{name}.svg").write_text(draw(calendar, theme))
