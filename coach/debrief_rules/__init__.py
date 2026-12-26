"""One module per debrief section. Each has answer(report), which fills only its own questions."""
from . import conditions, costs, errors, habits, leaders, polars, result, vmg

SECTIONS = (result, leaders, conditions, errors, costs, habits, vmg, polars)
