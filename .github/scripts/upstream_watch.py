import json, os, re, urllib.request, urllib.error
TOKEN = os.environ["GH_TOKEN"]; REPO = os.environ["GITHUB_REPOSITORY"]; UP = os.environ["UPSTREAM"]
OWNER = REPO.split("/")[0]
def api(path, data=None, method=None):
    req = urllib.request.Request("https://api.github.com" + path, method=method,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read()
        return json.loads(body) if body else {}
def raw(repo, ref, path):
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{repo}/{ref}/{path}", timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return ""
# keep the fork quiet: the author's own workflows (CI, releases, website…) stay off here
for wf in api(f"/repos/{REPO}/actions/workflows?per_page=100").get("workflows", []):
    if wf["name"] not in ("Upstream watch", "Phone APK (arm64)") and wf["state"] == "active":
        try: api(f"/repos/{REPO}/actions/workflows/{wf['id']}/disable", method="PUT")
        except Exception as e: print("could not disable", wf["name"], e)
cmp = api(f"/repos/{REPO}/compare/main...{UP.split('/')[0]}:{UP.split('/')[1]}:main")
ahead = cmp.get("ahead_by", 0)
print("upstream commits not in this fork:", ahead)
if not ahead:
    raise SystemExit(0)
head = cmp["commits"][-1]["sha"] if cmp.get("commits") else ""
def version(repo, ref):
    m = re.search(r'^version = "([^"]+)"', raw(repo, ref, "Cargo.toml"), re.M)
    return m.group(1) if m else "?"
old_v, new_v = version(REPO, "main"), version(UP, "main")
tags = [t["name"] for t in api(f"/repos/{UP}/tags?per_page=5")]
lines = []
lines.append(f"<!-- head:{head} -->")
lines.append(f"Tác giả MDM có **{ahead} thay đổi mới** chưa có trong fork này.")
lines.append("")
lines.append(f"- **Phiên bản:** `{old_v}` → `{new_v}`" + ("  ⚠️ **phiên bản mới!**" if old_v != new_v else ""))
if tags: lines.append(f"- **Tag mới nhất của tác giả:** `{tags[0]}`")
notes = []
for f in cmp.get("files", []):
    if f["filename"].startswith("changes/") and f["filename"].endswith(".md") and f["status"] == "added":
        txt = raw(UP, "main", f["filename"]).strip()
        if txt: notes.append(txt if len(txt) < 600 else txt[:600] + "…")
if notes:
    lines.append("")
    lines.append("### Ghi chú thay đổi (changelog)")
    for n in notes[:15]: lines.append("- " + n.replace("\n", " "))
lines.append("")
lines.append("### Các commit")
for c in cmp.get("commits", [])[-40:][::-1]:
    lines.append(f"- {c['commit']['message'].splitlines()[0]}")
if ahead > 40: lines.append(f"- … và {ahead - 40} commit cũ hơn")
lines.append("")
lines.append("---")
lines.append("Trả lời **`build`** để cập nhật fork và build APK mới cho điện thoại, hoặc **`skip`** để bỏ qua.")
body = "\n".join(lines)
title = f"MDM có cập nhật: {old_v} → {new_v} ({ahead} thay đổi)"
open_issues = api(f"/repos/{REPO}/issues?state=open&labels=mdm-update&per_page=5")
if open_issues:
    iss = open_issues[0]
    if f"<!-- head:{head} -->" in (iss.get("body") or ""):
        print("issue already up to date"); raise SystemExit(0)
    api(f"/repos/{REPO}/issues/{iss['number']}", {"title": title, "body": body}, "PATCH")
    api(f"/repos/{REPO}/issues/{iss['number']}/comments", {"body": "🔔 Có thêm thay đổi mới, nội dung issue đã được cập nhật."})
else:
    try:
        api(f"/repos/{REPO}/labels", {"name": "mdm-update", "color": "7c5cff"})
    except urllib.error.HTTPError:
        pass
    iss = api(f"/repos/{REPO}/issues", {"title": title, "body": body, "labels": ["mdm-update"], "assignees": [OWNER]})
print("issue", iss["number"])
