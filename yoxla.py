import re
import requests
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor

MAIN = "televizo-hamisi.m3u"
BACKUP = "elave-kanallar.m3u"
REPORT = "kanal-xetalari.txt"

def read_m3u(path):
    entries = []
    current = []
    try:
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    except FileNotFoundError:
        return entries

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):
            if current:
                entries.append(current)
            current = [line]
        elif current:
            current.append(line)
    if current:
        entries.append(current)
    return entries

def url_of(entry):
    return next((x for x in reversed(entry) if x.startswith("http")), "")

def name_of(entry):
    return entry[0].split(",")[-1].strip() if entry else ""

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def works(url):
    if not url:
        return False
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent":"Mozilla/5.0"})
        if r.status_code != 200:
            return False
        body = r.text[:100000]
        if "#EXTM3U" not in body:
            return len(r.content) > 1024
        for line in body.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                seg = urljoin(url, line)
                q = requests.get(seg, timeout=8, stream=True,
                                 headers={"User-Agent":"Mozilla/5.0"})
                ok = q.status_code == 200
                q.close()
                return ok
        return False
    except Exception:
        return False

main = read_m3u(MAIN)
backup = read_m3u(BACKUP)

alternatives = {}
for e in backup:
    n = norm(name_of(e))
    u = url_of(e)
    if n and u:
        alternatives.setdefault(n, []).append(e)

def check(e):
    u = url_of(e)
    return works(u)

with ThreadPoolExecutor(max_workers=40) as pool:
    results = list(pool.map(check, main))

output = []
errors = []
replaced = 0
good = 0

for e, ok in zip(main, results):
    if ok:
        output.append(e)
        good += 1
        continue

    n = norm(name_of(e))
    replacement = None
    for candidate in alternatives.get(n, []):
        if works(url_of(candidate)):
            replacement = candidate
            break

    if replacement:
        output.append(replacement)
        replaced += 1
    else:
        errors.append(name_of(e) + " | " + url_of(e))

with open(MAIN, "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for e in output:
        for line in e:
            f.write(line + "\n")

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(errors))

print("İşləyən saxlanıldı:", good)
print("Alternativlə əvəz edildi:", replaced)
print("Alternativ tapılmadı:", len(errors))
