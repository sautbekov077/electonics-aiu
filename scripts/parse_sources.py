#!/usr/bin/env python3
"""Парсинг текстовых источников базы вопросов в единый JSON."""
import re
import json
import html
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / 'База Вопросов'


def clean_latex(s: str) -> str:
    s = s.replace(r'\text{ XOR }', ' XOR ').replace(r'\text{XOR}', 'XOR')
    s = re.sub(r'\\text\{([^}]*)\}', r'\1', s)
    s = s.replace(r'\neg', '¬').replace(r'\cdot', '·').replace(r'\oplus', ' XOR ')
    s = re.sub(r'_\{([^}]*)\}', r'\1', s)
    s = re.sub(r'\$([^$]+)\$', r'\1', s)
    s = s.replace('\\', '')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def parse_checked_md():
    lines = (BASE / 'ВОПРОСЫ С ВАРИАНТАМИ.md').read_text().splitlines()
    out, cur = [], None
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith('—'):
            body = line.lstrip('—').strip()
            # иногда все варианты записаны в одну строку через « — »
            parts = [p.strip() for p in body.split('—') if p.strip()]
            if len(parts) > 1 and cur and not cur['variants']:
                for p in parts:
                    ok = p.endswith('✓')
                    if ok:
                        p = p[:-1].strip()
                    cur['variants'].append(clean_latex(p))
                    if ok:
                        cur['correct'] = len(cur['variants']) - 1
            else:
                for p in parts:
                    ok = p.endswith('✓')
                    if ok:
                        p = p[:-1].strip()
                    if cur:
                        cur['variants'].append(clean_latex(p))
                        if ok:
                            cur['correct'] = len(cur['variants']) - 1
        else:
            cur = {'question': clean_latex(line), 'variants': [], 'correct': None,
                   'source': 'ВОПРОСЫ С ВАРИАНТАМИ.md'}
            out.append(cur)
    return out


def parse_test_md():
    lines = (BASE / 'Тест_Электроника_и_цифровая_схемотехника.md').read_text().splitlines()
    out, cur = [], None
    for raw in lines:
        line = raw.strip()
        m = re.match(r'^(\d+)\)\s*(.*)$', line)
        if m:
            cur = {'number': int(m.group(1)), 'question': clean_latex(m.group(2)),
                   'variants': [], 'correct': None,
                   'source': 'Тест_Электроника_и_цифровая_схемотехника.md'}
            out.append(cur)
        elif line.startswith('*') and cur:
            cur['variants'].append(clean_latex(line.lstrip('*').strip()))
    return out


def parse_docx():
    # текст уже извлечён из word/document.xml
    import zipfile
    with zipfile.ZipFile(BASE / 'Цифровая_схемотехника_Вопросы_и_ответы.docx') as z:
        xml = z.read('word/document.xml').decode('utf-8')
    paras = re.findall(r'<w:p[ >].*?</w:p>', xml, flags=re.S)
    lines = []
    for p in paras:
        t = html.unescape(''.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>', p, flags=re.S))).strip()
        if t:
            lines.append(clean_latex(t))
    out = []
    for i, line in enumerate(lines):
        m = re.match(r'^Вопрос №\s*(\d+)\.\s*(.*)$', line)
        if m and i + 1 < len(lines) and lines[i + 1].startswith('Ответ:'):
            out.append({'number': int(m.group(1)), 'question': m.group(2).strip(),
                        'answer': lines[i + 1][len('Ответ:'):].strip(),
                        'source': 'Цифровая_схемотехника_Вопросы_и_ответы.docx'})
    return out


def norm(s: str) -> str:
    s = s.lower().replace('ё', 'е').replace('»', '').replace('«', '')
    s = re.sub(r'[^a-zа-я0-9]+', '', s)
    return s


def main():
    data = {
        'checked': parse_checked_md(),
        'test': parse_test_md(),
        'docx': parse_docx(),
    }
    Path('/tmp/text_questions.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))
    for k, v in data.items():
        print(k, len(v))
    bad = [q['question'] for q in data['checked'] if q['correct'] is None or len(q['variants']) != 5]
    print('bad checked:', bad)


if __name__ == '__main__':
    main()
