"""Writes 헌법/notes.json: the official 제정·개정이유 (reasons) and 제정·개정문 (promulgation texts) that the National
Law Information Center (law.go.kr) gives for each of the ten versions of 대한민국헌법, 헌법 제1호 (1948) to
헌법 제10호 (1987).

    python -X utf8 tools/constitution/revision_notes.py --repo DIR

For each version (its lsiSeq, as in the Source trailer of the commit that added it) the script asks law.go.kr's
side panel (LSW/lsRvsDocInfoR.do, lsRvsGubun=Rsn and Doc), turns the HTML into lines (block tags and <br> break
lines), and keeps every line after the panel heading (【제정·개정이유】 / 【제정·개정문】). It then checks that each
note occurs in the page text word for word ("N/N match"). Standard library only.
"""
import argparse
import html
import json
import os
import re
import urllib.parse
import urllib.request

SEQS = [53081, 53082, 53083, 53084, 53085, 53086, 53087, 53088, 53191, 61603]
URL = "https://www.law.go.kr/LSW/lsRvsDocInfoR.do"
PAGE = "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=%d"


def lines_of(b):
    b = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", b, flags=re.S)
    b = re.sub(r"<br\s*/?>", "\n", b, flags=re.I)
    b = re.sub(r"</?(p|div|h\d|li|tr|span class=\"bl\"|table|dl|dt|dd)\b[^>]*>", "\n", b, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", b))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return [l.strip() for l in t.split("\n") if l.strip()]


def get(seq, kind):
    data = urllib.parse.urlencode({"lsiSeq": seq, "lsRvsGubun": kind, "chrClsCd": "010202"}).encode()
    req = urllib.request.Request(URL, data=data, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    a = ap.parse_args()
    notes, ok, total = [], 0, 0
    for seq in SEQS:
        for kind, head in (("Doc", "【제정·개정문】"), ("Rsn", "【제정·개정이유】")):
            page = get(seq, kind)
            ls = lines_of(page)
            if head not in ls:
                continue
            i = ls.index(head)
            title = ls[i - 1]
            body = "\n".join(ls[i + 1:])
            if not body:
                continue
            notes.append({"provision": "대한민국헌법 " + title, "kind": head.strip("【】"), "note": body,
                          "source": PAGE % seq})
            flat = re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]+>", "", page)))
            total += 1
            ok += re.sub(r"\s+", "", body) in flat
    print("%d/%d match" % (ok, total))
    if ok != total:
        raise SystemExit("mismatch")
    out = os.path.join(a.repo, "헌법", "notes.json")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"status": [], "notes": notes}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("wrote", len(notes), "notes")


if __name__ == "__main__":
    main()
