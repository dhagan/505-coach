"""One module per debrief section. Each has answer(report), which fills only its own questions."""
from . import conditions, errors, habits, leaders, polars, result

SECTIONS = (result, leaders, conditions, errors, habits, polars)
