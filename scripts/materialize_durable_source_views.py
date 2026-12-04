from __future__ import annotations

import json
from pathlib import Path
import sys

# Running a file under scripts/ sets sys.path[0] to scripts/, not the
# repository root. Add the project root before importing source_engine.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from source_engine.durable_view import materialize_durable_source_views


if __name__ == "__main__":
    print(json.dumps(materialize_durable_source_views(), ensure_ascii=False, indent=2))
