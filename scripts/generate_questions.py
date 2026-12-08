#!/usr/bin/env python3
"""Создаёт runtime-базу только из вопросов, где правильный ответ указан в исходнике."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
src = json.loads(Path('/tmp/text_questions.json').read_text())['checked']

def norm(s):
    # сохраняем операторы (+, ·, ¬): «¬(A·B)» и «¬(A+B)» — разные вопросы
    s = re.sub(r'\s+', ' ', s.lower().replace('ё','е')).strip()
    return re.sub(r'[^a-zа-я0-9+·¬\-]+', '', s)

def topic(text):
    s = text.lower().replace('ё','е')
    if any(x in s for x in ['стабилитрон','варикап','диод', 'биполярн', 'транзистор']):
        return 'semiconductors' if not any(x in s for x in ['коэффициент усиления', 'h21']) else 'amplifiers'
    if any(x in s for x in ['счётчик', 'счетчик', 'модулю']):
        return 'counters'
    if any(x in s for x in ['триггер', 'регистр', 'последовательностн']):
        return 'memory'
    if any(x in s for x in ['дешифратор', 'шифратор', 'мультиплексор', 'демультиплексор', 'сумматор', 'вычитател', 'компаратор']):
        return 'combinational'
    return 'logic'

# Exact duplicates are removed before serialisation.  All correct indexes originate
# from the ✓ marker in the input Markdown, never from generated assumptions.
seen = set()
items = []
for q in src:
    key = norm(q['question'])
    if key in seen or q['correct'] is None or len(q['variants']) < 2:
        continue
    seen.add(key)
    items.append({
        'id': f'q-{len(items)+1:03}',
        'topic': topic(q['question']),
        'question': q['question'],
        'variants': q['variants'],
        'correct': q['correct'],
        'source': 'ВОПРОСЫ С ВАРИАНТАМИ.md (✓)'
    })

# --- добавления из скриншотов (OCR + визуальная сверка; см. build_extras.py) ---
extras_path = root / 'scripts' / 'extra_questions.json'
if extras_path.exists():
    for q in json.loads(extras_path.read_text()):
        key = norm(q['question'])
        if key in seen:
            print(f"EXTRA SKIPPED as duplicate: {q['question']}")
            continue
        seen.add(key)
        items.append({
            'id': f'q-{len(items)+1:03}',
            'topic': q['topic'],
            'question': q['question'],
            'variants': q['variants'],
            'correct': q['correct'],
            'source': q['source']
        })

out = root / 'src/data/questions.ts'
head = "import type { Question, Topic } from '../types'\n\n"
topics = """export const topics: Topic[] = [
  { id: 'logic', title: 'Основы логики', shortTitle: 'Логика', description: 'Логические элементы, алгебра и таблицы истинности', icon: 'logic' },
  { id: 'combinational', title: 'Комбинационные схемы', shortTitle: 'Комбинационные', description: 'Дешифраторы, шифраторы, мультиплексоры, сумматоры', icon: 'chip' },
  { id: 'memory', title: 'Триггеры и регистры', shortTitle: 'Триггеры', description: 'RS, D, JK, T-триггеры и регистры сдвига', icon: 'memory' },
  { id: 'counters', title: 'Счётчики', shortTitle: 'Счётчики', description: 'Синхронные и асинхронные счётчики, модуль счёта', icon: 'counter' },
  { id: 'semiconductors', title: 'Полупроводники', shortTitle: 'Полупроводники', description: 'Диоды, стабилитроны, варикапы, транзисторы', icon: 'diode' },
  { id: 'amplifiers', title: 'Усилители и режимы', shortTitle: 'Усилители', description: 'Коэффициент усиления, токи и включение транзистора', icon: 'amp' }
]

"""
out.write_text(head + topics + 'export const questions: Question[] = ' + json.dumps(items, ensure_ascii=False, indent=2) + '\n')
print(f'Generated {len(items)} unique questions')
print({k: sum(x['topic'] == k for x in items) for k in {x['topic'] for x in items}})
