from __future__ import annotations

import json

from source_engine.durable_view import materialize_durable_source_views


if __name__ == "__main__":
    print(json.dumps(materialize_durable_source_views(), ensure_ascii=False, indent=2))
