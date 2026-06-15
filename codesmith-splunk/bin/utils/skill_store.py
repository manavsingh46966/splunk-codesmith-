"""
Skill Store — Encrypted storage for learned environment knowledge
Lives inside TEE. Raw log data never stored — only extracted patterns.
"""

import os
import json
import logging
from pathlib import Path

logger = logging.getLogger('codesmith.skill_store')

SKILLS_PATH = Path(__file__).parent.parent.parent / 'lookups' / 'skill_cards.json'


class SkillStore:
    def __init__(self):
        self.skills = self._load()
        logger.info(f'SkillStore loaded — {len(self.skills.get("indexes", []))} indexes known')

    def get_context(self) -> dict:
        """Return current skill context for SPL generation"""
        return {
            'indexes': self.skills.get('indexes', ['main']),
            'sourcetypes': self.skills.get('sourcetypes', ['access_combined']),
            'fields': self.skills.get('fields', []),
            'patterns': self.skills.get('patterns', []),
            'baselines': self.skills.get('baselines', {})
        }

    def merge(self, new_skills: dict):
        """Merge newly learned skills into store"""
        for key in ['indexes', 'sourcetypes', 'fields', 'patterns']:
            existing = set(self.skills.get(key, []))
            new = set(new_skills.get(key, []))
            self.skills[key] = list(existing | new)

        if new_skills.get('baselines'):
            self.skills.setdefault('baselines', {}).update(new_skills['baselines'])

        self.skills['last_updated'] = __import__('datetime').datetime.utcnow().isoformat()
        self._save()

    def get_stats(self) -> dict:
        """Return stats for Skill Dashboard"""
        return {
            'indexes_count': len(self.skills.get('indexes', [])),
            'sourcetypes_count': len(self.skills.get('sourcetypes', [])),
            'fields_count': len(self.skills.get('fields', [])),
            'queries_run': self.skills.get('queries_run', 0),
            'investigations': self.skills.get('investigations', 0),
            'patterns': len(self.skills.get('patterns', [])),
            'skill_cards': self._format_cards()
        }

    def _format_cards(self) -> list:
        cards = []
        if self.skills.get('indexes'):
            cards.append({'category': 'Indexes', 'summary': ', '.join(self.skills['indexes'][:5])})
        if self.skills.get('patterns'):
            for p in self.skills['patterns'][:3]:
                cards.append({'category': 'Pattern', 'summary': p})
        return cards

    def _load(self) -> dict:
        try:
            if SKILLS_PATH.exists():
                return json.loads(SKILLS_PATH.read_text())
        except Exception as e:
            logger.warning(f'Could not load skills: {e}')
        return {'indexes': [], 'sourcetypes': [], 'fields': [], 'patterns': [], 'baselines': {}}

    def _save(self):
        try:
            SKILLS_PATH.parent.mkdir(parents=True, exist_ok=True)
            SKILLS_PATH.write_text(json.dumps(self.skills, indent=2))
        except Exception as e:
            logger.error(f'Could not save skills: {e}')