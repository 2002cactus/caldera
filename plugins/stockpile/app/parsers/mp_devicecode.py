import re

from app.objects.secondclass.c_fact import Fact
from app.objects.secondclass.c_relationship import Relationship
from app.utility.base_parser import BaseParser


class Parser(BaseParser):

    def parse(self, blob):
        relationships = []
        for match in re.findall(r'use code[:\s]+([A-Z0-9]{4,5}-[A-Z0-9]{4,5})', blob, flags=re.IGNORECASE):
            for mp in self.mappers:
                relationships.append(
                    Relationship(source=Fact(trait=mp.source, value=match.upper()),
                                 edge=mp.edge,
                                 target=Fact(mp.target, ''))
                )
        return relationships
