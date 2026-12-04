#!/usr/bin/env python3
"""Quét thư mục Google Drive công khai (đệ quy) -> data.json.
Dùng: python3 scripts/crawl.py [FOLDER_ID]
"""
import html, json, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT_ID = sys.argv[1] if len(sys.argv) > 1 else "1vjP6LuW5t6Ckr5QJmIT9swAkcdqHGwqo"
ENTRY = re.compile(
    r'id="entry-([\w-]+)".*?<a href="([^"]+)".*?<div class="flip-entry-title">(.*?)</div>', re.S)
MIME = re.compile(r'/type/([\w.+-]+/[\w.+-]+)')
TITLE = re.compile(r'<title>(.*?)</title>', re.S)

def fetch(fid):
    url = f"https://drive.google.com/embeddedfolderview?id={fid}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            if attempt == 3:
                print(f"  ! lỗi {fid}: {e}", file=sys.stderr)
                return ""
            time.sleep(2 * (attempt + 1))

def fetch_text(fid):
    url = f"https://drive.google.com/uc?export=download&id={fid}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if attempt == 3:
                print(f"  ! lỗi tải {fid}: {e}", file=sys.stderr)
                return ""
            time.sleep(2 * (attempt + 1))

TAG = re.compile(r"<[^>]+>")
LETTER = re.compile(r"^[A-Za-z][.)]\s+")

def plain(s):
    s = re.sub(r"</p>\s*<p>|<br\s*/?>", "\n", s or "")
    return html.unescape(TAG.sub("", s)).strip()

def parse_quiz(page):
    """Lấy quizData trong file trắc nghiệm -> dữ liệu chữ thuần (không giữ code gốc)."""
    m = re.search(r"quizData\s*=\s*", page)
    if not m:
        return None
    try:
        data, _ = json.JSONDecoder().raw_decode(page, m.end())
    except ValueError:
        return None
    questions = []
    for q in data.get("questions", []):
        pr = q.get("prompt", {})
        opts = [plain(a) for a in pr.get("answers", [])]
        expected = [chr(65 + i) for i in range(len(opts))]
        if all(LETTER.match(o) and o[0].upper() == e for o, e in zip(opts, expected)):
            opts = [LETTER.sub("", o) for o in opts]   # bỏ "A. " vì giao diện tự đánh chữ
        questions.append({
            "q": plain(pr.get("question")),
            "options": opts,
            "correct": [ord(c.lower()) - 97 for c in q.get("correct_response", [])],
            "explanation": plain(pr.get("explanation")),
        })
    return {"pass": data.get("pass_percent") or 70, "questions": questions}

def natkey(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

def crawl(fid, name, pool):
    page = fetch(fid)
    folders, files = [], []
    for chunk in page.split('<div class="flip-entry"')[1:]:
        m = ENTRY.search(chunk)
        if not m:
            continue
        eid, href, title = m.groups()
        title = html.unescape(title).strip()
        mm = MIME.search(chunk)
        if "/folders/" in href:
            folders.append((eid, title))
        else:
            files.append({"id": eid, "name": title, "mime": mm.group(1) if mm else ""})
    for f in files:
        if f["mime"] == "text/html":
            text = fetch_text(f["id"])
            quiz = parse_quiz(text)
            if quiz:
                f["quiz"] = quiz        # trắc nghiệm: hiển thị bằng giao diện của trang
            else:
                f["html"] = text        # bài đọc: hiển thị trong khung cách ly
    print(f"  {name}: {len(folders)} thư mục, {len(files)} file")
    children = list(pool.map(lambda f: crawl(f[0], f[1], pool), folders)) if folders else []
    return {
        "id": fid, "name": name,
        "folders": sorted(children, key=lambda x: natkey(x["name"])),
        "files": sorted(files, key=lambda x: natkey(x["name"])),
    }

if __name__ == "__main__":
    first = fetch(ROOT_ID)
    m = TITLE.search(first)
    root_name = html.unescape(m.group(1)).strip() if m else "Thư mục"
    with ThreadPoolExecutor(max_workers=6) as pool:
        tree = crawl(ROOT_ID, root_name, pool)
    tree["generated"] = time.strftime("%Y-%m-%d %H:%M")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=1)
    print("Đã ghi data.json")
