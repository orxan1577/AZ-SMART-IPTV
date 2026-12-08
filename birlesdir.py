import re
import shutil
from pathlib import Path

main = Path("televizo-hamisi.m3u")
new = Path.home() / "iptv-yoxlama/isleyen-kanallar.m3u"

shutil.copy2(main, "televizo-hamisi-ehtiyat.m3u")

def read_entries(path):
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    header = []
    entries = []
    current = []

    for line in lines:
        if line.startswith("#EXTINF"):
            if current:
                entries.append(current)
            current = [line]
        elif current:
            current.append(line)
        elif line.startswith("#EXTM3U"):
            header.append(line)

    if current:
        entries.append(current)

    return header or ["#EXTM3U"], entries

def name(entry):
    return entry[0].split(",", 1)[-1].strip()

def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

header, old = read_entries(main)
_, fresh = read_entries(new)

new_names = {norm(name(e)) for e in fresh}
result = []
seen = set()
replaced = 0
duplicates = 0

for e in old:
    k = norm(name(e))
    if k in new_names:
        replaced += 1
        continue
    if k in seen:
        duplicates += 1
        continue
    seen.add(k)
    result.append(e)

for e in fresh:
    k = norm(name(e))
    if k in seen:
        duplicates += 1
        continue
    seen.add(k)
    result.append(e)

with main.open("w", encoding="utf-8") as f:
    f.write("\n".join(header) + "\n")
    for e in result:
        f.write("\n".join(e) + "\n")

print("Yeni siyahıdan əlavə edildi:", len(fresh))
print("Köhnə kanallardan əvəz edildi:", replaced)
print("Təkrarlar silindi:", duplicates)
print("Yekun kanal sayı:", len(result))
print("Ehtiyat nüsxə: televizo-hamisi-ehtiyat.m3u")
