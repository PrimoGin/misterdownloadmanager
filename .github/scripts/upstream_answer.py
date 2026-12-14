import json, os, urllib.request, urllib.error
TOKEN = os.environ["GH_TOKEN"]; REPO = os.environ["GITHUB_REPOSITORY"]; N = os.environ["ISSUE"]
text = os.environ["TEXT"].strip().lower()
def api(path, data=None, method=None):
    req = urllib.request.Request("https://api.github.com" + path, method=method,
        data=None if data is None else json.dumps(data).encode(),
        headers={"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        b = r.read()
        return json.loads(b) if b else {}
def say(msg): api(f"/repos/{REPO}/issues/{N}/comments", {"body": msg})
first = text.split()[0] if text else ""
if first in ("skip", "bỏ", "bo", "/skip", "không", "khong"):
    say("👌 Đã bỏ qua lần cập nhật này. Khi có thay đổi mới, issue mới sẽ được tạo.")
    api(f"/repos/{REPO}/issues/{N}", {"state": "closed", "state_reason": "not_planned"}, "PATCH")
    raise SystemExit(0)
if first not in ("build", "/build", "có", "co", "ok", "yes"):
    raise SystemExit(0)
# 1. bring main up to date with the author's repo (GitHub's "Sync fork")
try:
    r = api(f"/repos/{REPO}/merge-upstream", {"branch": "main"}, "POST")
    print("sync:", r.get("message"))
except urllib.error.HTTPError as e:
    detail = e.read().decode("utf-8", "replace")[:300]
    say("⚠️ Không tự đồng bộ được với repo của tác giả (" + str(e.code) + ").\n\n"
        f"Bạn mở https://github.com/{REPO} , ở nhánh **main** bấm **Sync fork → Update branch**, "
        "rồi trả lời lại **`build`** trong issue này.\n\n<details><summary>chi tiết</summary>\n\n```\n" + detail + "\n```\n</details>")
    raise SystemExit(0)
# 2. build the phone APK from the updated main (that workflow reports back here)
api(f"/repos/{REPO}/actions/workflows/phone-apk.yml/dispatches",
    {"ref": "phone-build", "inputs": {"issue": str(N)}}, "POST")
say(f"🔨 Đã cập nhật mã nguồn và bắt đầu build (khoảng 30–60 phút). Theo dõi: https://github.com/{REPO}/actions/workflows/phone-apk.yml\n\nXong sẽ báo ở đây.")
