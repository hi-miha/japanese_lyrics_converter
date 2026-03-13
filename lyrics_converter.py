#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
일본어 가사 변환기
사전 준비: pip install pykakasi

실행 방법:
  python lyrics_converter.py          # 직접 입력 모드
  python lyrics_converter.py in.txt   # 파일 입력 → subtitles/ 에 저장
  python lyrics_converter.py in.txt out.txt
"""

import sys
from pathlib import Path

SUBTITLE_DIR = Path(__file__).parent / 'subtitles'
SUBTITLE_DIR.mkdir(exist_ok=True)

try:
    import pykakasi
except ImportError:
    print("[오류] pykakasi가 설치되어 있지 않습니다.")
    print("  pip install pykakasi  실행 후 다시 시도하세요.")
    sys.exit(1)

KKS = pykakasi.kakasi()

# ── 히라가나 → 한국어 음차 ────────────────────────────────────────
HIRA_KO = {
    # 2글자 조합 (반드시 1글자보다 먼저)
    'きゃ':'캬','きゅ':'큐','きょ':'쿄',
    'しゃ':'샤','しゅ':'슈','しょ':'쇼',
    'ちゃ':'챠','ちゅ':'츄','ちょ':'쵸',
    'にゃ':'냐','にゅ':'뉴','にょ':'뇨',
    'ひゃ':'햐','ひゅ':'휴','ひょ':'효',
    'みゃ':'먀','みゅ':'뮤','みょ':'묘',
    'りゃ':'랴','りゅ':'류','りょ':'료',
    'ぎゃ':'갸','ぎゅ':'규','ぎょ':'교',
    'じゃ':'자','じゅ':'주','じょ':'조',
    'びゃ':'뱌','びゅ':'뷰','びょ':'뵤',
    'ぴゃ':'퍄','ぴゅ':'퓨','ぴょ':'표',
    # 1글자
    'あ':'아','い':'이','う':'우','え':'에','お':'오',
    'か':'카','き':'키','く':'쿠','け':'케','こ':'코',
    'さ':'사','し':'시','す':'스','せ':'세','そ':'소',
    'た':'타','ち':'치','つ':'츠','て':'테','と':'토',
    'な':'나','に':'니','ぬ':'누','ね':'네','の':'노',
    'は':'하','ひ':'히','ふ':'후','へ':'헤','ほ':'호',
    'ま':'마','み':'미','む':'무','め':'메','も':'모',
    'や':'야','ゆ':'유','よ':'요',
    'ら':'라','り':'리','る':'루','れ':'레','ろ':'로',
    'わ':'와','を':'오',
    'が':'가','ぎ':'기','ぐ':'구','げ':'게','ご':'고',
    'ざ':'자','じ':'지','ず':'즈','ぜ':'제','ぞ':'조',
    'だ':'다','ぢ':'지','づ':'즈','で':'데','ど':'도',
    'ば':'바','び':'비','ぶ':'부','べ':'베','ぼ':'보',
    'ぱ':'파','ぴ':'피','ぷ':'푸','ぺ':'페','ぽ':'포',
}

# っ 뒤 글자 → 받침 자음 (뒤 글자의 첫소리 기준)
DOUBLE_PATCHIM = {
    'か':'ㄱ','き':'ㄱ','く':'ㄱ','け':'ㄱ','こ':'ㄱ',
    'が':'ㄱ','ぎ':'ㄱ','ぐ':'ㄱ','げ':'ㄱ','ご':'ㄱ',
    'さ':'ㅅ','し':'ㅅ','す':'ㅅ','せ':'ㅅ','そ':'ㅅ',
    'ざ':'ㅅ','じ':'ㅅ','ず':'ㅅ','ぜ':'ㅅ','ぞ':'ㅅ',
    'た':'ㅅ','ち':'ㅅ','つ':'ㅅ','て':'ㅅ','と':'ㅅ',
    'だ':'ㅅ','で':'ㅅ','ど':'ㅅ',
    'ぱ':'ㅂ','ぴ':'ㅂ','ぷ':'ㅂ','ぺ':'ㅂ','ぽ':'ㅂ',
    'ば':'ㅂ','び':'ㅂ','ぶ':'ㅂ','べ':'ㅂ','ぼ':'ㅂ',
}

# 받침 자음 → 유니코드 오프셋
PATCHIM_OFFSET = {
    'ㄱ': 1, 'ㄴ': 4, 'ㄷ': 7, 'ㄹ': 8,
    'ㅁ': 16, 'ㅂ': 17, 'ㅅ': 19, 'ㅇ': 21,
}


def combine_patchim(prev_char: str, patchim: str) -> str | None:
    """한글 글자에 받침을 합성. 이미 받침 있으면 None 반환."""
    if not prev_char or not (0xAC00 <= ord(prev_char) <= 0xD7A3):
        return None
    base = ord(prev_char) - 0xAC00
    if base % 28 != 0:      # 이미 받침 있음
        return None
    offset = PATCHIM_OFFSET.get(patchim, 0)
    if offset == 0:
        return None
    return chr(ord(prev_char) + offset)


def contains_japanese(text: str) -> bool:
    """히라가나·가타카나·한자 포함 여부."""
    for ch in text:
        cp = ord(ch)
        if (0x3040 <= cp <= 0x309F or   # 히라가나
                0x30A0 <= cp <= 0x30FF or   # 가타카나
                0x4E00 <= cp <= 0x9FFF):    # 한자
            return True
    return False


def to_hiragana(text: str) -> str:
    return ''.join(item['hira'] for item in KKS.convert(text))


def hira_to_korean(hira: str) -> str:
    result = []
    i = 0
    while i < len(hira):
        ch = hira[i]

        # 장음 ー 스킵
        if ch == 'ー':
            i += 1
            continue

        # 촉음 っ → 뒤 글자 첫소리를 받침으로
        if ch == 'っ':
            nxt = hira[i+1] if i + 1 < len(hira) else ''
            patchim = DOUBLE_PATCHIM.get(nxt)
            if patchim and result:
                merged = combine_patchim(result[-1], patchim)
                if merged:
                    result[-1] = merged
            i += 1
            continue

        # ん → 앞 글자에 ㄴ 받침 합성, 안 되면 '은' 단독
        if ch == 'ん':
            if result:
                merged = combine_patchim(result[-1], 'ㄴ')
                if merged:
                    result[-1] = merged
                else:
                    result.append('은')
            else:
                result.append('은')
            i += 1
            continue

        # 2글자 조합 먼저
        two = hira[i:i+2]
        if two in HIRA_KO:
            result.append(HIRA_KO[two])
            i += 2
            continue

        # 1글자
        result.append(HIRA_KO.get(ch, ch))
        i += 1

    return ''.join(result)


def convert(input_text: str, output_path: Path):
    lines = [l for l in input_text.splitlines() if l.strip()]
    if not lines:
        print("변환할 가사가 없습니다.")
        return

    out_lines = []
    preview = []   # 미리보기용 (최대 3줄)

    for orig in lines:
        if not contains_japanese(orig):
            # 영어 등 비일본어 줄 → 원문만
            out_lines.extend([orig, ''])
            continue

        hira = to_hiragana(orig)
        ko   = hira_to_korean(hira)
        out_lines.extend([orig, hira, ko, ''])

        if len(preview) < 3:
            preview.append((orig, hira, ko))

    # 마지막 빈 줄 제거
    while out_lines and out_lines[-1] == '':
        out_lines.pop()

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out_lines))

    print(f"저장 완료 → {output_path}\n")
    print("── 미리보기 ──")
    for orig, hira, ko in preview:
        print(orig)
        print(hira)
        print(ko)
        print()


def main():
    print("일본어 가사 변환기\n")

    # ── 파일 모드 ──────────────────────────────────────────
    if len(sys.argv) >= 2:
        input_file = sys.argv[1]
        out_name   = sys.argv[2] if len(sys.argv) >= 3 else Path(input_file).stem + '_converted.txt'
        output_path = SUBTITLE_DIR / out_name
        try:
            with open(input_file, encoding='utf-8') as f:
                text = f.read()
        except FileNotFoundError:
            print(f"파일을 찾을 수 없습니다: {input_file}")
            sys.exit(1)
        convert(text, output_path)
        return

    # ── 직접 입력 모드 ─────────────────────────────────────
    print("가사를 붙여넣으세요. 완료 후 빈 줄에서 Enter 2번.\n")
    lines, empty = [], 0
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == '':
            empty += 1
            if empty >= 2:
                break
            lines.append(line)
        else:
            empty = 0
            lines.append(line)

    while lines and lines[-1] == '':
        lines.pop()

    text = '\n'.join(lines)
    if not text.strip():
        print("입력된 내용이 없습니다.")
        sys.exit(1)

    out = input("\n저장할 파일명 (기본값: output.txt): ").strip() or 'output.txt'
    if not out.endswith('.txt'):
        out += '.txt'
    convert(text, SUBTITLE_DIR / out)


if __name__ == '__main__':
    main()