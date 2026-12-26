"""Começo do aplicativo no Android (entra no pacote com o nome main.py, que é o que a montagem exige)."""
import os
import sys

os.environ.setdefault("BACKLOG_ANDROID", "1")

import nativo  # noqa: E402

sys.exit(nativo.main())
