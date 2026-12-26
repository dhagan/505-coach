"""One module per debrief section. Each has answer(report), which fills only its own questions."""
from . import advice, conditions, costs, errors, habits, leaders, polars, result, vmg

SECTIONS = (result, leaders, conditions, errors, costs, advice, habits, vmg, polars)
