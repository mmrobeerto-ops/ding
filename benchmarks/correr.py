import sys, csv, multiprocessing as mp, time
from generar import CLASES, generar
from solucionadores import SOLUCIONADORES

LIMITE = 10.0
def tarea(args):
    nombre, clase, n, R, sem = args
    w, p, c = generar(clase, n, R, sem)
    try:
        v, opt, dt = SOLUCIONADORES[nombre](w, p, c, LIMITE)
    except Exception as e:
        v, opt, dt = -1, False, -1; print("ERR", nombre, clase, n, R, e, flush=True)
    return nombre, clase, n, R, sem, v, opt, dt

def con_tiempo(args, tope=LIMITE * 3 + 20):
    with mp.get_context("spawn").Pool(1) as pool:
        r = pool.apply_async(tarea, (args,))
        try: return r.get(timeout=tope)
        except mp.TimeoutError:
            pool.terminate(); return (*args, -1, False, tope)

if __name__ == "__main__":
    sizes = [int(x) for x in sys.argv[1].split(",")]; Rs = [int(float(x)) for x in sys.argv[2].split(",")]
    out = sys.argv[3]
    with open(out, "a", newline="") as f:
        wr = csv.writer(f)
        for clase in CLASES:
            for n in sizes:
                for R in Rs:
                    for sem in range(3):
                        for nombre in SOLUCIONADORES:
                            fila = con_tiempo((nombre, clase, n, R, sem))
                            wr.writerow(fila); f.flush()
                            print(*fila, flush=True)
