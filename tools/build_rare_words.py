"""레어 아이템 이름 단어(접두어·접미어) 공식 한글 사전 만들기 → data/rare_words.json

레어 이름은 게임 데이터 Words 테이블의 ITEM_PREFIX(1) + ITEM_SUFFIX(2) 단어를 이어 붙인 것.
GGG 패치 서버에서 Words 테이블을 영어·한국어로 뽑아(pathofexile-dat, Node 필요) 같은 줄끼리 짝지음.

  python tools/build_rare_words.py            # 최신 패치
  python tools/build_rare_words.py 3.30.0.6   # 패치 지정

출력: {"patch": "...", "pre": {"beast": "야수의", ...}, "suf": {"grip": "손아귀", "claw": ["갈퀴", "클로"], ...}}
      (같은 영문 접미어가 아이템 종류마다 다르게 번역되면 목록)
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "rare_words.json"
LATEST = "https://raw.githubusercontent.com/poe-tool-dev/latest-patch-version/main/latest.txt"
ITEM_PREFIX, ITEM_SUFFIX = 1, 2


def main() -> int:
    patch = sys.argv[1] if len(sys.argv) > 1 else urllib.request.urlopen(LATEST, timeout=30).read().decode().strip()
    npx = shutil.which("npx")
    if not npx:
        print("npx(Node) 가 없어 건너뜀 — 기존 rare_words.json 유지")
        return 1
    work = Path(tempfile.mkdtemp(prefix="rare_words_"))
    try:
        (work / "config.json").write_text(json.dumps({
            "patch": patch, "files": [], "translations": ["English", "Korean"],
            "tables": [{"name": "Words", "columns": ["Wordlist", "Text", "Text2"]}],
        }), encoding="utf-8")
        subprocess.run([npx, "-y", "pathofexile-dat"], cwd=work, check=True)
        en = json.loads((work / "tables" / "English" / "Words.json").read_text(encoding="utf-8"))
        ko = json.loads((work / "tables" / "Korean" / "Words.json").read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if len(en) != len(ko):
        raise SystemExit("영어·한국어 Words 줄 수가 달라요")
    pre: dict[str, set] = {}
    suf: dict[str, set] = {}
    for a, b in zip(en, ko):
        if a["Text"] != b["Text"]:
            raise SystemExit(f"줄 짝이 안 맞아요: {a['Text']} / {b['Text']}")
        e, k = a["Text2"].strip(), b["Text2"].strip()
        if not e or not k:
            continue
        if a["Wordlist"] == ITEM_PREFIX:
            pre.setdefault(e.lower(), set()).add(k)
        elif a["Wordlist"] == ITEM_SUFFIX:
            suf.setdefault(e.lower(), set()).add(k)

    def flat(d: dict[str, set]) -> dict:
        return {w: (sorted(v)[0] if len(v) == 1 else sorted(v)) for w, v in sorted(d.items())}

    out = {"patch": patch, "pre": flat(pre), "suf": flat(suf)}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    amb = [w for w, v in out["suf"].items() if isinstance(v, list)]
    print(f"rare_words.json: patch {patch}, 접두 {len(out['pre'])}, 접미 {len(out['suf'])} (종류별로 다른 접미 {len(amb)}: {amb})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
