import time

def ding_rust(w, p, c, limite):
    from ding import resolver
    t0 = time.perf_counter(); r = resolver(w, p, c, motor="rust")
    return r.valor, r.demostrado, time.perf_counter() - t0

def ortools_knapsack(w, p, c, limite):
    from ortools.algorithms.python import knapsack_solver as ks
    s = ks.KnapsackSolver(ks.SolverType.KNAPSACK_MULTIDIMENSION_BRANCH_AND_BOUND_SOLVER, "k")
    s.set_time_limit(limite)
    t0 = time.perf_counter(); s.init(p, [w], [c]); v = s.solve()
    return v, s.is_solution_optimal(), time.perf_counter() - t0

def cpsat(w, p, c, limite):
    from ortools.sat.python import cp_model
    m = cp_model.CpModel(); x = [m.NewBoolVar("") for _ in w]
    m.Add(sum(a * b for a, b in zip(w, x)) <= c); m.Maximize(sum(a * b for a, b in zip(p, x)))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = limite; s.parameters.num_workers = 2
    t0 = time.perf_counter(); st = s.Solve(m); dt = time.perf_counter() - t0
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE): return int(s.ObjectiveValue()), st == cp_model.OPTIMAL, dt
    return 0, False, dt

def highs(w, p, c, limite):
    import highspy, numpy as np
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("time_limit", float(limite))
    h.setOptionValue("mip_rel_gap", 0.0); h.setOptionValue("mip_abs_gap", 0.0)
    n = len(w); inf = highspy.kHighsInf
    lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = 1
    lp.col_cost_ = np.array(p, dtype=float); lp.col_lower_ = np.zeros(n); lp.col_upper_ = np.ones(n)
    lp.row_lower_ = np.array([-inf]); lp.row_upper_ = np.array([float(c)])
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_ = np.arange(n + 1, dtype=np.int32); lp.a_matrix_.index_ = np.zeros(n, dtype=np.int32)
    lp.a_matrix_.value_ = np.array(w, dtype=float)
    lp.sense_ = highspy.ObjSense.kMaximize; lp.integrality_ = [highspy.HighsVarType.kInteger] * n
    h.passModel(lp)
    t0 = time.perf_counter(); h.run(); dt = time.perf_counter() - t0
    sol = h.getSolution().col_value; val = int(round(sum(pi for pi, xi in zip(p, sol) if xi > 0.5)))
    return val, h.getModelStatus() == highspy.HighsModelStatus.kOptimal, dt

SOLUCIONADORES = {"ding": ding_rust, "ortools_bb": ortools_knapsack, "cpsat": cpsat, "highs": highs}
