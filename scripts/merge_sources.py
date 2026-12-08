#!/usr/bin/env python3
"""Склеивает текстовые источники и скриншоты в один список уникальных вопросов."""
import json
import re
from pathlib import Path


def norm(s: str) -> str:
    s = s.lower().replace('ё', 'е')
    s = re.sub(r'[^a-zа-я0-9]+', '', s)
    return s


def strip_fmt(s: str) -> str:
    s = s.replace('¬', 'не ').replace('·', '').replace('–', '-').replace('—', '-')
    s = s.replace('xor', ' или ').replace('ё', 'е')
    s = re.sub(r'[^a-zа-я0-9]+', ' ', s.lower()).strip()
    return s


def load(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else []


def main():
    text = load('/tmp/text_questions.json')
    land = load('/tmp/land_questions.json')
    port = load('/tmp/port_questions.json')

    records = []

    def add(q, variants, correct, source, number=None):
        if not q or len(variants) < 2 or correct is None or not (0 <= correct < len(variants)):
            return
        records.append({
            'question': q.strip(),
            'variants': [str(v).strip() for v in variants],
            'correct': correct,
            'source': source,
            'number': number
        })

    # 1. MD с галочками — эталон
    for q in text.get('checked', []):
        add(q['question'], q['variants'], q['correct'], 'md-answers')

    # 2. DOCX — эталон
    for q in text.get('docx', []):
        ans = q['answer']
        matches = [i for i, v in enumerate([ans])]
        add(q['question'], [ans], 0, 'docx', q.get('number'))

    # 3. Тест без ответов: ищем ответ по совпадению вопроса с эталонами
    answers_by_q = {}
    for r in records:
        answers_by_q.setdefault(norm(r['question']), r['variants'][r['correct']])

    for q in text.get('test', []):
        key = norm(q['question'])
        answer = answers_by_q.get(key)
        if answer is None:
            # нечёткое совпадение вопроса
            from difflib import SequenceMatcher
            best, score = None, 0
            for k, v in answers_by_q.items():
                s = SequenceMatcher(None, key, k).ratio()
                if s > score:
                    best, score = v, s
            if score >= 0.93:
                answer = best
        correct = None
        if answer:
            na = norm(answer)
            for i, v in enumerate(q['variants']):
                if norm(v) == na or na in norm(v) or norm(v) in na:
                    correct = i
                    break
        if correct is None:
            add(q['question'], q['variants'], None, 'test-unresolved', q.get('number'))
        else:
            add(q['question'], q['variants'], correct, 'test', q.get('number'))

    # 4. Скриншоты с красным радио
    for group in (land, port):
        for q in group:
            add(q.get('question', ''), q.get('variants', []), q.get('correctIndex'),
                'screenshot', q.get('questionNumber'))

    # дедупликация по нормализованному тексту вопроса
    merged = {}
    for r in records:
        key = norm(r['question'])
        if key not in merged:
            merged[key] = r
            merged[key]['sources'] = [r['source']]
        else:
            merged[key]['sources'].append(r['source'])

    out = list(merged.values())
    Path('/tmp/merged_review.json').write_text(json.dumps(out, ensure_ascii=False, indent=2))
    print('records:', len(records), 'unique:', len(out))
    from collections import Counter
    print(Counter(s for r in out for s in r['sources']))
    unresolved = [r for r in out if r['source'] == 'test-unresolved']
    print('unresolved:', len(unresolved))
    for r in unresolved:
        print(' -', r['number'], r['question'])


if __name__ == '__main__':
    main()
