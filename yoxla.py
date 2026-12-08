import re
import requests
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor

MAIN = "televizo-hamisi.m3u"
BACKUP = "elave-kanallar.m3u"
REPORT = "kanal-xetalari.txt"

def read_m3u(path):
    entries, current = [], []
    try:
        lines = open(path, encoding="utf-8", errors="ignore").read().splitlines()
    except FileNotFoundError:
        return entries

    for line in lines:
        line = line.strip()
        if line.startswith("#EXTINF"):
            if current:
                entries.append(current)
            current = [line]
        elif current:
            current.append(line)

    if current:
        entries.append(current)
    return entries

def get_url(entry):
    return next((x for x in reversed(entry)
                 if x.startswith(("http://", "https://"))), "")

def get_name(entry):
    return entry[0].split(",")[-1].strip()

def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())

def works(url):
    if not url:
        return False
    try:
        h = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=h, timeout=6, stream=True)
        if r.status_code != 200:
            r.close()
            return False

        data = r.raw.read(65536)
        r.close()
        text = data.decode("utf-8", errors="ignore")

        if "#EXTM3U" in text:
            for line in text.splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    segment = urljoin(url, line)
                    s = requests.get(segment, headers=h,
                                     timeout=6, stream=True)
                    ok = s.status_code == 200
                    s.close()
                    return ok
            return False

        return len(data) > 100

    except Exception:
        return False

main = read_m3u(MAIN)
backup = read_m3u(BACKUP)

alternatives = {}
for e in backup:
    key = norm(get_name(e))
    if key and get_url(e):
        alternatives.setdefault(key, []).append(e)

def check(e):
    return works(get_url(e))

with ThreadPoolExecutor(max_workers=100) as pool:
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

    replacement = None
    key = norm(get_name(e))

    for candidate in alternatives.get(key, [])[:2]:
        if works(get_url(candidate)):
            replacement = candidate
            break

    if replacement:
        output.append(replacement)
        replaced += 1
    else:
        output.append(e)
        errors.append(get_name(e) + " | " + get_url(e))

with open(MAIN, "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for e in output:
        f.write("\n".join(e) + "\n")

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(errors))

print("İşləyən saxlanıldı:", good)
print("Alternativlə əvəz edildi:", replaced)
print("İşləməyən, köhnə linki saxlanılan:", len(errors))
