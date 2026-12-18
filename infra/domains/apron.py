"""Atribuição discreta a posições por restrições de intervalo e largura."""

from ..core import label
from ..intake import Invalid
from ..lab import number


def allocate(data):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import lil_matrix

    flights, stands = data["flights"], data["stands"]
    if not 1 <= len(flights) <= 50 or not 1 <= len(stands) <= 20:
        raise Invalid("Use até 50 voos e 20 posições.")
    for items in [flights, stands]:
        if len({label(x["id"]) for x in items}) != len(items):
            raise Invalid("Identificadores duplicados.")
    turn = number(data["buffer"], 0, 120)
    m = len(stands)
    size = m * len(flights)
    upper = np.ones(size)
    costs = [number(s["cost"]) for s in stands] * len(flights)
    constraints = []
    for i, f in enumerate(flights):
        if number(f["end"], 0, 1440) <= number(f["start"], 0, 1440):
            raise Invalid("Fim deve ser posterior ao início.")
        for j, s in enumerate(stands):
            if number(f["span"], 1, 200) > number(s["width"], 1, 300):
                upper[i * m + j] = 0
        for k, g in enumerate(flights[:i]):
            if max(f["start"], g["start"]) < min(f["end"], g["end"]) + turn:
                constraints.extend((i * m + j, k * m + j) for j in range(m))
    a = lil_matrix((len(flights) + len(constraints), size))
    lower = np.zeros(a.shape[0])
    for i in range(len(flights)):
        a[i, i * m : (i + 1) * m] = 1
        lower[i] = 1
    for i, (x, y) in enumerate(constraints, len(flights)):
        a[i, x] = a[i, y] = 1
    solution = milp(
        costs,
        integrality=np.ones(size),
        bounds=Bounds(0, upper),
        constraints=LinearConstraint(a.tocsr(), lower, 1),
        options={"time_limit": 5},
    )
    if solution.status == 2:
        return {
            "rows": [],
            "message": "Sem alocação viável. Confira larguras, sobreposições e intervalo de liberação.",
        }
    if not solution.success:
        raise Invalid("O solver atingiu o limite antes de comprovar uma solução.")
    rows = [
        {
            "Voo": f["id"],
            "Início (min)": f["start"],
            "Fim (min)": f["end"],
            "Posição": stands[j]["id"],
            "Custo (R$)": costs[i * m + j],
        }
        for i, f in enumerate(flights)
        for j in range(m)
        if solution.x[i * m + j] > 0.5
    ]
    return {
        "rows": rows,
        "message": f"Custo mínimo no modelo discreto • R$ {solution.fun:.2f}",
    }
