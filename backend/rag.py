"""Local TF-IDF vector retrieval over HomeEase's approved fictional Markdown files.

This provides vector-based text retrieval without a large embedding model. It is
not a transformer-based semantic embedding model; that can be a future upgrade.
"""
import re
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
KB_DIR = ROOT / 'rag' / 'knowledge_base'


def split_documents():
    chunks=[]
    for path in sorted(KB_DIR.glob('*.md')):
        raw=path.read_text(encoding='utf-8')
        sections=re.split(r'(?=^##? )', raw, flags=re.MULTILINE)
        for section in sections:
            content=section.strip()
            if not content: continue
            title=content.splitlines()[0].lstrip('# ').strip()
            chunks.append({'source':path.name, 'section':title, 'text':content})
    return chunks


class KnowledgeBase:
    def __init__(self):
        self.chunks=split_documents()
        self.vectorizer=TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        self.matrix=self.vectorizer.fit_transform([c['text'] for c in self.chunks]) if self.chunks else None

    def retrieve(self, question, top_k=3, min_score=0.075):
        if not self.chunks or not question.strip(): return []
        vector=self.vectorizer.transform([question])
        scores=cosine_similarity(vector, self.matrix).ravel()
        ranked=sorted(enumerate(scores), key=lambda item:item[1], reverse=True)
        selected=[]
        used=set()

        # Small topic hints help short questions reach the right document section.
        # Text still comes from the existing approved knowledge base (no new facts).
        topic_hints=(
            (r'\bpaint(?:ing)?\b', '02_services.md', 'Painting'),
            (r'\b(cost|costs|price|prices|pricing|quote|estimate)\b',
             '04_policies.md', 'Pricing and estimates'),
            (r'\b(change|modify|edit|cancel|cancellation|update)\b',
             '04_policies.md', 'Scheduling and cancellations'),
            (r'\b(review|confirm|confirmation)\b.*\b(request|submission|details)\b|'
             r'\b(request|details)\b.*\b(review|confirm|confirmation)\b',
             '04_policies.md', 'Request process'),
            (r'\b(privacy|contact information|personal information|personal data)\b',
             '04_policies.md', 'Privacy and demo data'),
        )
        for pattern,source,title in topic_hints:
            if re.search(pattern,question,re.I):
                for i,chunk in enumerate(self.chunks):
                    if i not in used and chunk['source']==source and chunk['section']==title:
                        selected.append({**chunk,'score':round(float(scores[i]),3)})
                        used.add(i)
                        break

        for i,score in ranked:
            if len(selected)>=top_k: break
            if i in used or score<min_score: continue
            # A document title by itself contains no answer, so omit title-only chunks.
            if len(self.chunks[i]['text'].splitlines())==1: continue
            selected.append({**self.chunks[i], 'score':round(float(score),3)})
            used.add(i)
        return selected[:top_k]
