"""Print measured size of the local fictional knowledge base."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
paths = sorted((ROOT / 'rag' / 'knowledge_base').glob('*.md'))
print('HomeEase fictional knowledge base')
print('Markdown files:', len(paths))
print('Total words:', sum(len(re.findall(r'\b\w+\b', p.read_text(encoding='utf-8'))) for p in paths))
print('Sections:', sum(len(re.findall(r'^## ',p.read_text(encoding='utf-8'), re.M)) for p in paths))
for p in paths:
    print('-', p.name)
