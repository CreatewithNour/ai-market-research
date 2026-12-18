"""Generate fictional annotations only for the bundled review fixture."""

import json
import sys
from pathlib import Path

from market_research.imports import read
from market_research.store import digest

defaults = {"rights": "redistributable"} if "--demo-export" in sys.argv else {}
records = list(read(Path(__file__).with_name("reviews.csv"), defaults, {}))
print(
    json.dumps(
        {
            "synthetic": True,
            "run": sys.argv[1],
            "reviews": [
                {
                    "evidence_id": digest(
                        ["synthetic-demo", records[0].model_dump(mode="json")]
                    ),
                    "origin": "example-a",
                    "source_family": "fictional reviews",
                    "market_match": False,
                    "quality": "limited",
                    "justification": "Synthetic statement with no geographic attribution",
                    "codes": [
                        {
                            "field": "pain",
                            "span": "the handle feels short",
                            "theme": "handle length",
                            "rationale": "Subjective assessment only",
                            "opportunity": "Investigate handle fit by use case.",
                        }
                    ],
                }
            ],
        },
        indent=2,
    )
)
