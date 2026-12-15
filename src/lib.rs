//! Núcleo en Rust del ding: cotas, cortes seguros (Ding), búsqueda estoica y vía rápida.
use pyo3::prelude::*;

fn kmax(pref: &[f64], cap: f64) -> usize {
    if cap < 0.0 { return 0; }
    let (mut lo, mut hi) = (0usize, pref.len() - 1);
    while lo < hi {
        let m = (lo + hi + 1) / 2;
        if pref[m] <= cap { lo = m } else { hi = m - 1 }
    }
    lo
}

#[inline]
fn lineal<F: Fn(usize) -> bool>(orden: &[usize], vals: &[f64], w: &[f64], mut cap: f64, activo: F) -> f64 {
    if cap < 0.0 { return f64::NEG_INFINITY; }
    let mut total = 0.0;
    for &i in orden {
        if !activo(i) || vals[i] <= 0.0 { continue; }
        if w[i] <= cap { cap -= w[i]; total += vals[i]; } else { return total + vals[i] * cap / w[i]; }
    }
    total
}

fn ordenar(vals: &[f64], w: &[f64]) -> Vec<usize> {
    let mut o: Vec<usize> = (0..w.len()).collect();
    o.sort_by(|&a, &b| (vals[b] / w[b]).partial_cmp(&(vals[a] / w[a])).unwrap().then(a.cmp(&b)));
    o
}

fn prefijos(todos: &[i64]) -> Vec<f64> {
    let mut s: Vec<f64> = todos.iter().map(|&x| x as f64).collect();
    s.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mut pref = Vec::with_capacity(s.len() + 1); pref.push(0.0);
    for x in s { let u = *pref.last().unwrap() + x; pref.push(u); }
    pref
}

struct Modelo { w: Vec<f64>, v: Vec<f64>, vl: Vec<f64>, o1: Vec<usize>, o2: Vec<usize>, pref: Vec<f64>, lam: f64 }

impl Modelo {
    fn nuevo(w: &[i64], v: &[i64], pref: Vec<f64>, lam: f64) -> Self {
        let w: Vec<f64> = w.iter().map(|&x| x as f64).collect();
        let v: Vec<f64> = v.iter().map(|&x| x as f64).collect();
        let vl: Vec<f64> = v.iter().map(|&x| x - lam).collect();
        let o1 = ordenar(&v, &w); let o2 = ordenar(&vl, &w);
        Modelo { w, v, vl, o1, o2, pref, lam }
    }
    #[inline]
    fn cota<F: Fn(usize) -> bool + Copy>(&self, cap: f64, activo: F) -> f64 {
        let a = lineal(&self.o1, &self.v, &self.w, cap, activo);
        let b = self.lam * kmax(&self.pref, cap) as f64 + lineal(&self.o2, &self.vl, &self.w, cap, activo);
        a.min(b)
    }
}

fn holgura(x: f64) -> f64 { 1e-9 * x.abs() + 1e-6 }

fn sintonizar_int(pesos: &[i64], valores: &[i64], capacidad: i64) -> (f64, f64) {
    let w: Vec<f64> = pesos.iter().map(|&x| x as f64).collect();
    let v: Vec<f64> = valores.iter().map(|&x| x as f64).collect();
    let pref = prefijos(pesos);
    let cap = capacidad as f64; let k = kmax(&pref, cap) as f64;
    let o_v = ordenar(&v, &w);
    let f = |lam: f64| {
        let vl: Vec<f64> = v.iter().map(|&x| x - lam).collect();
        let o = ordenar(&vl, &w);
        lam * k + lineal(&o, &vl, &w, cap, |_| true)
    };
    let (mut lo, mut hi) = (0.0f64, v.iter().cloned().fold(0.0, f64::max));
    for _ in 0..60 {
        let (a, b) = (lo + (hi - lo) / 3.0, hi - (hi - lo) / 3.0);
        if f(a) <= f(b) { hi = b } else { lo = a }
    }
    let lam = (lo + hi) / 2.0;
    (lam, f(lam).min(lineal(&o_v, &v, &w, cap, |_| true)))
}

fn cortes_int(m: &Modelo, capacidad: i64, piso: i64, paso: i64, en_sol: &[bool]) -> (Vec<usize>, Vec<usize>) {
    let (cap, lb, g) = (capacidad as f64, piso as f64, paso as f64);
    let (mut dentro, mut nudo) = (Vec::new(), Vec::new());
    for i in 0..m.w.len() {
        let sin_i = |j: usize| j != i;
        if en_sol[i] {
            if m.cota(cap, sin_i) < lb + g - holgura(lb) { dentro.push(i) } else { nudo.push(i) }
        } else if m.v[i] + m.cota(cap - m.w[i], sin_i) >= lb + g - holgura(lb) {
            nudo.push(i)
        }
    }
    (dentro, nudo)
}

struct Busqueda<'a> { m: &'a Modelo, wi: &'a [i64], vi: &'a [i64], pos: Vec<usize>, mejor: i64, sel: Vec<usize>,
                      camino: Vec<usize>, nodos: u64, limite: u64, agotado: bool, paso: f64 }

impl<'a> Busqueda<'a> {
    fn explorar(&mut self, k: usize, r: i64, val: i64) {
        if self.agotado { return; }
        self.nodos += 1;
        if self.nodos > self.limite { self.agotado = true; return; }
        if val > self.mejor { self.mejor = val; self.sel = self.camino.clone(); }
        if k == self.m.o1.len() { return; }
        let pos = &self.pos;
        let techo = val as f64 + self.m.cota(r as f64, |j| pos[j] >= k);
        if techo + holgura(techo) < self.mejor as f64 + self.paso { return; }
        let i = self.m.o1[k];
        if self.wi[i] <= r {
            self.camino.push(i);
            self.explorar(k + 1, r - self.wi[i], val + self.vi[i]);
            self.camino.pop();
        }
        self.explorar(k + 1, r, val);
    }
}

fn estoico_int(pesos: &[i64], valores: &[i64], capacidad: i64, piso: i64, lam: f64, pref: Vec<f64>,
               limite: u64, paso: i64) -> (i64, Option<Vec<usize>>, bool, u64) {
    let m = Modelo::nuevo(pesos, valores, pref, lam);
    let mut pos = vec![0usize; pesos.len()];
    for (k, &i) in m.o1.iter().enumerate() { pos[i] = k; }
    let mut b = Busqueda { m: &m, wi: pesos, vi: valores, pos, mejor: piso, sel: vec![], camino: vec![],
                           nodos: 0, limite, agotado: false, paso: paso as f64 };
    b.explorar(0, capacidad, 0);
    let sel = if b.mejor > piso { Some(b.sel.clone()) } else { None };
    (b.mejor, sel, !b.agotado, b.nodos)
}

#[pyfunction]
fn sintonizar(py: Python<'_>, pesos: Vec<i64>, valores: Vec<i64>, capacidad: i64) -> (f64, f64) {
    py.allow_threads(|| sintonizar_int(&pesos, &valores, capacidad))
}

#[pyfunction]
#[pyo3(signature = (pesos, valores, capacidad, lam, piso, en_sol, paso=1))]
fn cortes(py: Python<'_>, pesos: Vec<i64>, valores: Vec<i64>, capacidad: i64, lam: f64, piso: i64,
          en_sol: Vec<bool>, paso: i64) -> (Vec<usize>, Vec<usize>) {
    py.allow_threads(|| {
        let m = Modelo::nuevo(&pesos, &valores, prefijos(&pesos), lam);
        cortes_int(&m, capacidad, piso, paso, &en_sol)
    })
}

#[pyfunction]
#[pyo3(signature = (pesos, valores, capacidad, piso, lam, todos_pesos, limite=5_000_000, paso=1))]
fn estoico(py: Python<'_>, pesos: Vec<i64>, valores: Vec<i64>, capacidad: i64, piso: i64, lam: f64,
           todos_pesos: Vec<i64>, limite: u64, paso: i64) -> (i64, Option<Vec<usize>>, bool, u64) {
    py.allow_threads(|| estoico_int(&pesos, &valores, capacidad, piso, lam, prefijos(&todos_pesos), limite, paso))
}

/// Vía rápida completa en Rust: voraz -> cota -> cortes de Ding -> estoico.
/// Devuelve (valor, selección, demostrado, caminos, techo, lambda).
#[pyfunction]
#[pyo3(signature = (pesos, valores, capacidad, limite=1_000_000, paso=1, inicial=None))]
fn rapido(py: Python<'_>, pesos: Vec<i64>, valores: Vec<i64>, capacidad: i64, limite: u64, paso: i64,
          inicial: Option<Vec<usize>>) -> (i64, Vec<usize>, bool, u64, f64, f64) {
    py.allow_threads(|| {
        let n = pesos.len();
        let (lam, techo) = sintonizar_int(&pesos, &valores, capacidad);
        let m = Modelo::nuevo(&pesos, &valores, prefijos(&pesos), lam);
        // solución inicial: voraz que sigue llenando, o la que nos pasen
        let mut en_sol = vec![false; n];
        let mut sel: Vec<usize> = Vec::new();
        match inicial {
            Some(s) => { for i in s { if i < n && !en_sol[i] { en_sol[i] = true; sel.push(i); } } }
            None => {
                let mut r = capacidad;
                for &i in &m.o1 { if pesos[i] <= r { r -= pesos[i]; en_sol[i] = true; sel.push(i); } }
            }
        }
        let lb: i64 = sel.iter().map(|&i| valores[i]).sum();
        let techo_i = (techo + holgura(techo)).floor() as i64;
        if lb + paso > techo_i { return (lb, sel, true, 0, techo, lam); }
        let (dentro, nudo) = cortes_int(&m, capacidad, lb, paso, &en_sol);
        let r = capacidad - dentro.iter().map(|&i| pesos[i]).sum::<i64>();
        let base: i64 = dentro.iter().map(|&i| valores[i]).sum();
        let (pw, pv): (Vec<i64>, Vec<i64>) = nudo.iter().map(|&i| (pesos[i], valores[i])).unzip();
        let (val, ch, fin, nodos) = estoico_int(&pw, &pv, r, lb - base, lam, m.pref.clone(), limite, paso);
        match ch {
            Some(c) if base + val > lb => {
                let mut s = dentro.clone(); s.extend(c.into_iter().map(|t| nudo[t]));
                (base + val, s, fin, nodos, techo, lam)
            }
            _ => (lb, sel, fin, nodos, techo, lam),
        }
    })
}


/// Programación dinámica en el nudo con estados no dominados (peso, valor) y poda por cota.
/// Devuelve (valor, selección, terminó, estados_máximos).
fn dp_nudo_int(pesos: &[i64], valores: &[i64], capacidad: i64, piso: i64, paso: i64, max_estados: usize,
               lam: f64, pref_todos: &[f64]) -> (i64, Option<Vec<usize>>, bool, usize) {
    let n = pesos.len();
    let w: Vec<f64> = pesos.iter().map(|&x| x as f64).collect();
    let v: Vec<f64> = valores.iter().map(|&x| x as f64).collect();
    let o = ordenar(&v, &w);
    // sumas acumuladas en el orden por rendimiento, para la cota de lo que falta
    let mut pw = vec![0i64; n + 1]; let mut pv = vec![0i64; n + 1];
    for k in 0..n { pw[k + 1] = pw[k] + pesos[o[k]]; pv[k + 1] = pv[k] + valores[o[k]]; }
    let cota_resto = |k: usize, r: i64| -> f64 {        // relajación lineal con los objetos o[k..]
        if r < 0 { return f64::NEG_INFINITY; }
        let objetivo = pw[k] + r;
        let j = match pw[k..].binary_search(&objetivo) { Ok(x) => k + x, Err(x) => k + x - 1 };
        let mut val = (pv[j] - pv[k]) as f64;
        if j < n { let resto = (objetivo - pw[j]) as f64; val += valores[o[j]] as f64 * resto / pesos[o[j]] as f64; }
        val
    };
    // historia: arena de (objeto, padre)
    let mut arena: Vec<(u32, u32)> = vec![(u32::MAX, u32::MAX)];
    let mut estados: Vec<(i64, i64, u32)> = vec![(0, 0, 0)];
    let mut mejor = piso; let mut mejor_h: Option<u32> = None; let mut pico = 1usize;
    let g = paso as f64;
    let vl: Vec<f64> = v.iter().map(|&x| x - lam).collect();
    let o2 = ordenar(&vl, &w);
    let mut pos1 = vec![0usize; n];
    for (k, &i) in o.iter().enumerate() { pos1[i] = k; }
    // para la capa k: sumas acumuladas (peso, valor-lam) de los objetos o[k..] en el orden o2
    let capa_card = |k: usize| -> (Vec<f64>, Vec<f64>, Vec<usize>) {
        let mut cw = vec![0.0]; let mut cv = vec![0.0]; let mut ids = Vec::new();
        for &i in &o2 { if pos1[i] >= k && vl[i] > 0.0 { cw.push(cw.last().unwrap() + w[i]); cv.push(cv.last().unwrap() + vl[i]); ids.push(i); } }
        (cw, cv, ids)
    };
    let cota_card = |c: &(Vec<f64>, Vec<f64>, Vec<usize>), r: f64| -> f64 {
        if r < 0.0 { return f64::NEG_INFINITY; }
        let (cw, cv, ids) = c;
        let j = match cw.binary_search_by(|x| x.partial_cmp(&r).unwrap()) { Ok(x) => x, Err(x) => x - 1 };
        let mut val = cv[j];
        if j < ids.len() { let i = ids[j]; val += vl[i] * (r - cw[j]) / w[i]; }
        lam * kmax(pref_todos, r) as f64 + val
    };
    for k in 0..n {
        let i = o[k]; let (wi, vi) = (pesos[i], valores[i]);
        let card = if lam > 0.0 { Some(capa_card(k + 1)) } else { None };
        let techo_de = |ew: i64| -> f64 {
            let r = capacidad - ew;
            let a = cota_resto(k + 1, r);
            match &card { Some(c) => a.min(cota_card(c, r as f64)), None => a }
        };
        let mut nuevos: Vec<(i64, i64, u32)> = Vec::with_capacity(estados.len());
        for &(ew, ev, h) in &estados {
            if ew + wi <= capacidad {
                arena.push((i as u32, h));
                nuevos.push((ew + wi, ev + vi, (arena.len() - 1) as u32));
            }
        }
        // mezclar por peso y quedarse con los no dominados que todavía pueden ganar
        let mut res: Vec<(i64, i64, u32)> = Vec::with_capacity(estados.len() + nuevos.len());
        let (mut a, mut b) = (0usize, 0usize);
        let mut ultimo_v = i64::MIN;
        while a < estados.len() || b < nuevos.len() {
            let tomar_a = b >= nuevos.len() || (a < estados.len() && (estados[a].0 < nuevos[b].0
                || (estados[a].0 == nuevos[b].0 && estados[a].1 >= nuevos[b].1)));
            let st = if tomar_a { a += 1; estados[a - 1] } else { b += 1; nuevos[b - 1] };
            if st.1 <= ultimo_v { continue; }            // dominado: pesa más y no vale más
            ultimo_v = st.1;
            if st.1 > mejor { mejor = st.1; mejor_h = Some(st.2); }
            let techo = st.1 as f64 + techo_de(st.0);
            if techo + holgura(techo) < mejor as f64 + g { continue; }
            res.push(st);
        }
        // segunda pasada: con el mejor actualizado, podar otra vez
        res.retain(|st| { let t = st.1 as f64 + techo_de(st.0); t + holgura(t) >= mejor as f64 + g || st.1 == mejor });
        estados = res;
        pico = pico.max(estados.len());
        if estados.len() > max_estados || arena.len() > 40 * max_estados {
            return (mejor, reconstruir(&arena, mejor_h), false, pico);
        }
    }
    (mejor, reconstruir(&arena, mejor_h), true, pico)
}

fn reconstruir(arena: &[(u32, u32)], h: Option<u32>) -> Option<Vec<usize>> {
    let mut h = h?; let mut sel = Vec::new();
    while h != 0 { let (i, p) = arena[h as usize]; sel.push(i as usize); h = p; }
    Some(sel)
}

#[pyfunction]
#[pyo3(signature = (pesos, valores, capacidad, piso, paso=1, max_estados=2_000_000, lam=0.0, todos_pesos=None))]
fn dp_nudo(py: Python<'_>, pesos: Vec<i64>, valores: Vec<i64>, capacidad: i64, piso: i64, paso: i64,
           max_estados: usize, lam: f64, todos_pesos: Option<Vec<i64>>) -> (i64, Option<Vec<usize>>, bool, usize) {
    py.allow_threads(|| {
        let pref = prefijos(todos_pesos.as_deref().unwrap_or(&pesos));
        dp_nudo_int(&pesos, &valores, capacidad, piso, paso, max_estados, lam, &pref)
    })
}

#[pymodule]
fn _nucleo(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(sintonizar, m)?)?;
    m.add_function(wrap_pyfunction!(cortes, m)?)?;
    m.add_function(wrap_pyfunction!(estoico, m)?)?;
    m.add_function(wrap_pyfunction!(rapido, m)?)?;
    m.add_function(wrap_pyfunction!(dp_nudo, m)?)?;
    Ok(())
}
