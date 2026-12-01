"""
Loads the rule book from data/ (YAML). No rule logic lives in code.

Adding a sector = add data/rules/sectors/<key>.yaml + mark it covered in
registry.yaml. Nothing in this file or the engine changes.
"""
from functools import lru_cache
from pathlib import Path
import yaml
from .models import Node, Rule, Scheme, Sector
from ..schemas.facts import BusinessFacts
from .. import config


class RuleBookError(Exception):
    pass


class RuleBook:
    def __init__(self, data_dir: Path, strict_verified: bool = False):
        self.data_dir = Path(data_dir)
        self.strict_verified = strict_verified
        reg = self._yaml("registry.yaml")
        self.snapshot_date = str(reg.get("snapshot_date", ""))
        self.sectors: dict[str, Sector] = {s["key"]: Sector(**s) for s in reg["sectors"]}
        self.horizontal: list[Rule] = []
        for f in sorted((self.data_dir / "rules" / "horizontal").glob("*.yaml")):
            self.horizontal += [Rule(**r) for r in self._yaml(f.relative_to(self.data_dir)).get("rules", [])]
        self.sector_rules: dict[str, list[Rule]] = {}
        for s in self.sectors.values():
            if s.status == "covered":
                if not s.rule_file:
                    raise RuleBookError(f"Sector {s.key} is covered but has no rule_file")
                data = self._yaml(Path("rules") / "sectors" / s.rule_file)
                self.sector_rules[s.key] = [Rule(**r) for r in data.get("rules", [])]
        schemes_file = self.data_dir / "schemes" / "schemes.yaml"
        self.schemes = [Scheme(**s) for s in self._yaml("schemes/schemes.yaml").get("schemes", [])] \
            if schemes_file.exists() else []
        self._check_integrity()

    def _yaml(self, rel) -> dict:
        path = self.data_dir / rel
        if not path.exists():
            raise RuleBookError(f"Missing rule file: {path}")
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    def _check_integrity(self):
        ids = [r.id for r in self.all_rules()]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise RuleBookError(f"Duplicate rule ids: {sorted(dupes)}")
        known = set(ids)
        fields = set(BusinessFacts.model_fields)
        for r in self.all_rules():
            for d in r.depends_on:
                if d not in known:
                    raise RuleBookError(f"{r.id} depends on unknown rule {d}")
            for cond in (r.applies_if, r.official_timeline_if):
                bad = _facts_in(cond) - fields
                if bad:
                    raise RuleBookError(f"{r.id} uses unknown fact(s) {sorted(bad)}")

    def all_rules(self) -> list[Rule]:
        return self.horizontal + [r for rules in self.sector_rules.values() for r in rules]

    def usable(self, rule) -> bool:
        """In strict (production) mode unverified rules are ignored."""
        return rule.verified or not self.strict_verified

    def rules_for(self, sector: str | None) -> list[Rule]:
        rules = list(self.horizontal)
        if sector and sector in self.sector_rules:
            rules += self.sector_rules[sector]
        return [r for r in rules if self.usable(r)]

    def get(self, rule_id: str) -> Rule | None:
        return next((r for r in self.all_rules() if r.id == rule_id), None)


def _facts_in(node: Node | None) -> set[str]:
    if node is None:
        return set()
    if node.fact is not None:
        return {node.fact}
    return set().union(*(_facts_in(c) for c in (node.all or node.any)))


@lru_cache(maxsize=1)
def default_rulebook() -> RuleBook:
    return RuleBook(config.DATA_DIR, config.STRICT_VERIFIED)
