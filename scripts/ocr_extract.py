#!/usr/bin/env python3
"""OCR-батч по скриншотам Platonus: текст (Tesseract rus+eng) + детект красной радиокнопки.

Пишет /tmp/opencode/ocr_candidates.json — сырые кандидаты (сегменты по заголовкам
«Вопрос № N»), ещё без дедупликации и без очистки текста.
"""
import csv
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT / 'База Вопросов'
TESS = '/tmp/opencode/tess/root/usr/bin/tesseract'
ENV = dict(os.environ)
ENV['LD_LIBRARY_PATH'] = '/tmp/opencode/tess/root/usr/lib/x86_64-linux-gnu:' + ENV.get('LD_LIBRARY_PATH', '')
ENV['TESSDATA_PREFIX'] = '/tmp/opencode/tess/root/usr/share/tesseract-ocr/5/tessdata'

HEADER_RE = re.compile(
    r'(вопрос|вопр\w*|сурак|сұрак|сүрак|сур\w*|вопросы|bопрос)[^0-9]{0,4}?(\d{1,2})(?!\d)',
    re.I)


def ocr_words(path):
    r = subprocess.run([TESS, str(path), 'stdout', '-l', 'rus+eng', '--psm', '6', 'tsv'],
                       capture_output=True, text=True, env=ENV)
    rows = list(csv.DictReader(io.StringIO(r.stdout), delimiter='\t', quoting=csv.QUOTE_NONE))
    words = []
    for row in rows:
        try:
            conf = float(row['conf'])
        except Exception:
            conf = -1
        text = (row.get('text') or '').strip()
        if conf < 0 or not text:
            continue
        words.append({
            'text': text, 'conf': conf,
            'x': int(row['left']), 'y': int(row['top']),
            'w': int(row['width']), 'h': int(row['height']),
            'block': row['block_num'], 'par': row['par_num'], 'line': row['line_num'],
        })
    return words


def red_contours(path):
    """Кандидаты в радиокнопки: красные почти-квадратные контуры."""
    img = cv2.imread(str(path))
    if img is None:
        return []
    H, W = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array([0, 80, 80]), np.array([10, 255, 255])) | \
           cv2.inRange(hsv, np.array([170, 80, 80]), np.array([180, 255, 255]))
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = []
    min_side = max(10.0, 0.008 * W)
    max_side = 0.055 * W + 20
    for c in cnts:
        x, y, w, h = cv2.boundingRect(c)
        area = cv2.contourArea(c)
        if not (min_side <= w <= max_side and min_side <= h <= max_side):
            continue
        ar = w / max(h, 1)
        if not (0.72 <= ar <= 1.38):
            continue
        fill = area / max(w * h, 1)
        if not (0.5 <= fill <= 0.95):
            continue
        if area > 0.004 * W * H:  # логотип/кнопки крупнее радиокнопок
            continue
        out.append({'x': int(x), 'y': int(y), 'w': int(w), 'h': int(h),
                    'cx': int(x + w / 2), 'cy': int(y + h / 2), 'area': float(area)})
    out.sort(key=lambda r: (r['cy'], r['cx']))
    return out


def is_photo(W, H):
    return W > 1000 and H / max(W, 1) >= 0.7


def clean_words(words, W, H, radios):
    """Отсекаем сайдбар слева и слова внутри bbox выбранных радиокнопок."""
    photo = is_photo(W, H)
    portrait = W < H
    left_crop = 0.0 if portrait else (0.11 * W if photo else 0.075 * W)
    kept = []
    for wd in words:
        x2 = wd['x'] + wd['w']
        if x2 < left_crop:
            continue
        hit = False
        for rb in radios:
            if not (x2 <= rb['x'] - 3 or wd['x'] >= rb['x'] + rb['w'] + 3 or
                    wd['y'] + wd['h'] <= rb['y'] - 3 or wd['y'] >= rb['y'] + rb['h'] + 3):
                hit = True
                break
        if hit:
            continue
        kept.append(wd)
    return kept


RADIO_JUNK = {'о', 'o', '©', 'ono', 'о\'', 'о"', '°', '®', '|', '||', '—', '–', '-', '_', 'e'}


def build_lines(words):
    groups = {}
    for wd in words:
        groups.setdefault((wd['block'], wd['par'], wd['line']), []).append(wd)
    lines = []
    for ws in groups.values():
        ws.sort(key=lambda w: w['x'])
        text = ' '.join(w['text'] for w in ws)
        lines.append({
            'text': text, 'words': [w['text'] for w in ws],
            'x': min(w['x'] for w in ws), 'y': min(w['y'] for w in ws),
            'x2': max(w['x'] + w['w'] for w in ws), 'y2': max(w['y'] + w['h'] for w in ws),
            'h': max(w['y'] + w['h'] for w in ws) - min(w['y'] for w in ws),
            'conf': sum(w['conf'] for w in ws) / len(ws),
        })
    lines.sort(key=lambda l: (l['y'], l['x']))
    return lines


TRAILING_JUNK = {'|', '||', 'ii', 'ul', 'me', 'i', 'l', '©', 'me', '|'}


def clean_line_text(line, radio_x=None):
    toks = list(line['words'])
    while len(toks) > 1 and toks[-1] in TRAILING_JUNK:
        toks.pop()
    # ведущий мусор радиокнопок / вертикальных полос
    while len(toks) > 1 and toks[0] in RADIO_JUNK:
        toks.pop(0)
    while len(toks) > 1 and toks[0] in {'|', '||', '!', 'i', '1', '}'} and line['x'] < 0.12 * 1600:
        # одиночный мусорный первый токен в строках с занятой левой колонкой
        if toks[0] in {'|', '||', '!'}:
            toks.pop(0)
        else:
            break
    return ' '.join(toks).strip()


def alnum_len(s):
    return len(re.sub(r'[^0-9a-zа-яё]', '', s.lower()))


def is_junk_line(text, conf):
    t = text.strip()
    if not t:
        return True
    if conf < 30:
        return True
    if 'platonus' in t.lower() and ('©' in t or 'v6' in t or 'build' in t):
        return True
    if alnum_len(t) == 0:
        return True
    if alnum_len(t) <= 2 and len(t.split()) <= 2 and not re.search(r'[а-яёa-z]', t, re.I):
        # короткие строки без букв (мусор OCR по иконкам) — но цифры-варианты ("1","0") имеют conf обычно высокий
        if conf < 75:
            return True
    return False


def parse_image(path):
    from PIL import Image
    W, H = Image.open(path).size
    radios_all = red_contours(path)
    words = clean_words(ocr_words(path), W, H, radios_all)
    lines = build_lines(words)
    for ln in lines:
        ln['text'] = clean_line_text(ln)

    headers = []
    # заголовок: «Вопрос № 36» / «Сурак№53» / OCR-вариант «CypakN231» (Сұрақ №31)
    lookalike_to_cyr = str.maketrans({'a': 'а', 'c': 'с', 'e': 'е', 'o': 'о', 'p': 'р',
                                      'x': 'х', 'y': 'у', 'b': 'в', 'h': 'н', 'k': 'к',
                                      'm': 'м', 't': 'т'})
    header_pat = re.compile(r'(вопрос|сурак|вопр|сур)[№\s]*(?:no|n|№)?\s*°?\s*(\d{1,3})', re.I)
    for i, ln in enumerate(lines):
        norm_line = ln['text'].lower().translate(lookalike_to_cyr)
        m = header_pat.search(norm_line)
        if m:
            digits = m.group(2)
            if len(digits) > 2:  # «N231»: № прочитался как «2», номер — последние 2 цифры
                digits = digits[-2:]
            num = int(digits)
            if 1 <= num <= 99:
                headers.append({'idx': i, 'num': num, 'y': ln['y'], 'line': ln['text']})
    # дедуп заголовков с одинаковым номером подряд
    dedup_headers = []
    for hd in headers:
        if dedup_headers and hd['num'] == dedup_headers[-1]['num'] and hd['y'] - dedup_headers[-1]['y'] < 150:
            continue
        dedup_headers.append(hd)
    headers = dedup_headers

    candidates = []
    for hi, hd in enumerate(headers):
        y0 = hd['y']
        y1 = headers[hi + 1]['y'] if hi + 1 < len(headers) else H
        seg_lines = [ln for ln in lines if y0 < ln['y'] < y1]
        # обрезка по футеру / пагинации
        cut_y = y1
        for ln in seg_lines:
            low = ln['text'].lower()
            if 'platonus' in low and ('©' in ln['text'] or '6.26' in ln['text'] or 'v6' in low or 'build' in low):
                cut_y = min(cut_y, ln['y'])
                break
        seg_lines = [ln for ln in seg_lines if ln['y'] < cut_y]
        seg_lines = [ln for ln in seg_lines if not is_junk_line(ln['text'], ln['conf'])]

        # радиокнопка сегмента: центры внутри (y0, y1); берём самую «радиокнопочную» —
        # левую среди попавших в диапазон, с площадью до ... логотипы отсечены выше
        seg_radios = [r for r in radios_all if y0 < r['cy'] < y1]
        # в одиночных скриншотах возможен бейдж уведомлений выше заголовка — он вне сегмента
        radio = seg_radios[0] if seg_radios else None
        # если радиокнопок несколько — оставляем те, что правее сайдбара и ближе к вариантам;
        # для списка: по одной на вопрос, первая в сегменте
        if len(seg_radios) > 1:
            # выбираем радио с минимальным x среди тех, чья cy ниже первой строки после заголовка
            radio = min(seg_radios, key=lambda r: r['x'])

        if not seg_lines:
            candidates.append({'image': path.name, 'size': [W, H], 'number': hd['num'],
                               'header': hd['line'], 'question': '', 'variants': [], 'correct': None,
                               'radio': radio, 'radios_all': seg_radios, 'error': 'empty segment'})
            continue

        if radio:
            indent_thr = radio['x'] + radio['w'] * 0.75
        else:
            xs = sorted(ln['x'] for ln in seg_lines[:8])
            indent_thr = (xs[0] + xs[-1]) / 2 if xs else W * 0.15

        q_lines, v_lines = [], []
        seen_variant = False
        for ln in seg_lines:
            if ln['x'] >= indent_thr:
                seen_variant = True
                v_lines.append(ln)
            elif not seen_variant:
                q_lines.append(ln)
            else:
                # строка левее колонки вариантов после их начала: пагинация/хинты — игнор
                continue

        # пагинация: обрежем v_lines по строке из одних чисел-разделителей "1 2 3 ..."
        trimmed = []
        for ln in v_lines:
            toks = ln['text'].split()
            digit_toks = [t for t in toks if re.fullmatch(r'\d+[\]\)\}\,]?', t.replace(']', '').replace(')', '') or t.isdigit())]
            if len(toks) >= 4 and len(digit_toks) >= 4:
                break
            trimmed.append(ln)
        v_lines = trimmed

        # группировка в варианты по вертикальным зазорам
        variants = []
        med_h = 20
        if v_lines:
            hs = sorted(ln['h'] for ln in v_lines if ln['h'] > 0)
            med_h = hs[len(hs) // 2] if hs else 20
            thr = max(1.9 * med_h, med_h + 14)
            cur = [v_lines[0]]
            gaps = []
            for prev, cur_ln in zip(v_lines, v_lines[1:]):
                pitch = cur_ln['y'] - prev['y']
                if pitch > thr:
                    variants.append(cur)
                    cur = [cur_ln]
                    gaps.append(pitch)
                else:
                    cur.append(cur_ln)
            variants.append(cur)
            # если групп слишком много (>6) — сливаем по наименьшим зазорам до 5
            while len(variants) > 6:
                pitches = []
                for a, b in zip(variants, variants[1:]):
                    pitches.append(b[0]['y'] - a[-1]['y'])
                k = int(np.argmin(pitches))
                variants[k:k+2] = [variants[k] + variants[k+1]]
        # варианты-одиночки рядом с красной кнопкой иногда не распознаются вообще:
        # восстанавливаем пустые слоты по шагу строк и позиции радиокнопки
        missing_variant = False
        if len(variants) >= 2:
            tops = [g[0]['y'] for g in variants]
            pitches = [b - a for a, b in zip(tops, tops[1:])]
            med_pitch = sorted(pitches)[len(pitches) // 2] if pitches else 0
            if med_pitch > 0:
                if radio and tops[0] - radio['y'] > 0.7 * med_pitch:
                    fake = {'text': '', 'y': radio['y'], 'y2': radio['y'] + med_h}
                    variants.insert(0, [fake])
                    missing_variant = True
                # внутренние пропуски: шаг ~2x медианного
                fixed = [variants[0]]
                for gi in range(1, len(variants)):
                    prev_top = fixed[-1][0]['y']
                    cur_top = variants[gi][0]['y']
                    gap = cur_top - prev_top
                    if gap > 1.6 * med_pitch:
                        fake = {'text': '', 'y': prev_top + med_pitch,
                                'y2': prev_top + med_pitch + med_h}
                        fixed.append([fake])
                        missing_variant = True
                    fixed.append(variants[gi])
                variants = fixed
        variant_texts = [' '.join(l['text'] for l in g).strip() for g in variants]

        correct = None
        if radio and variants:
            best_i, best_d = None, None
            for i, g in enumerate(variants):
                gy0, gy1 = g[0]['y'], g[-1]['y2']
                if gy0 <= radio['cy'] <= gy1:
                    d = 0
                else:
                    d = min(abs(radio['cy'] - gy0), abs(radio['cy'] - gy1))
                if best_d is None or d < best_d:
                    best_i, best_d = i, d
            correct = best_i

        question = ' '.join(l['text'] for l in q_lines).strip()
        confs = [l['conf'] for l in q_lines + v_lines]
        candidates.append({
            'image': path.name, 'size': [W, H], 'number': hd['num'], 'header': hd['line'],
            'question': question, 'variants': variant_texts, 'correct': correct,
            'radio': radio, 'radios_found': len(seg_radios),
            'indent_thr': indent_thr,
            'conf': float(sum(confs) / len(confs)) if confs else 0.0,
            'missing_variant': missing_variant,
            'q_line_count': len(q_lines), 'v_line_count': len(v_lines),
        })
    return candidates


def main():
    targets = sys.argv[1:]
    out_path = ROOT.parent / 'tmp' / 'ocr_candidates.json' if False else Path('/tmp/opencode/ocr_candidates.json')
    if targets:
        files = [Path(t) for t in targets]
    else:
        files = sorted(IMG_DIR.glob('*.jpg'))
    all_c = []
    for i, f in enumerate(files, 1):
        try:
            cands = parse_image(f)
        except Exception as e:
            print(f'[{i}/{len(files)}] {f.name}: ERROR {e}', file=sys.stderr)
            continue
        for c in cands:
            c['file'] = str(f.relative_to(ROOT)) if str(f).startswith(str(ROOT)) else str(f)
        all_c.extend(cands)
        ok = sum(1 for c in cands if c['question'] and c['correct'] is not None)
        print(f'[{i}/{len(files)}] {f.name}: {len(cands)} seg, ok={ok}', file=sys.stderr)
    Path('/tmp/opencode').mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(all_c, ensure_ascii=False, indent=1))
    print(f'Total candidates: {len(all_c)} -> {out_path}', file=sys.stderr)


if __name__ == '__main__':
    main()
