# inteligencia.py
# Búsqueda A* y Voraz.
import heapq
import math
import time

# heurísticas
def h_manhattan(a, b):
    return abs(a[0]-b[0]) + abs(a[1]-b[1])

def h_euclid(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def coste_paso(a, b):
    # coste 1 para movimientos ortogonales, sqrt(2) si es diagonal
    if abs(a[0]-b[0]) == 1 and abs(a[1]-b[1]) == 1:
        return math.sqrt(2)
    return 1.0

def costo_ruta(ruta):
#Devuelve el coste total sumando cada paso de la ruta.
    if not ruta or len(ruta) < 2:
        return 0.0
    total = 0.0
    for a, b in zip(ruta, ruta[1:]):
        total += coste_paso(a, b)
    return total

class Cuad:
#Representa la cuadrícula: tamaño, obstáculos, inicio y meta.
    def __init__(self, cols, filas):
        self.cols = int(cols)
        self.filas = int(filas)
        self.obst = set()    # conjunto de tuplas (x,y)
        self.ini = None
        self.fin = None

    def dentro(self, n):
        x,y = n
        return 0 <= x < self.cols and 0 <= y < self.filas

    def vecinos(self, n, diag=False):
        x,y = n
        dirs = [(1,0),(-1,0),(0,1),(0,-1)]
        if diag:
            dirs += [(1,1),(1,-1),(-1,1),(-1,-1)]
        res = []
        for dx,dy in dirs:
            nx,ny = x+dx, y+dy
            if 0 <= nx < self.cols and 0 <= ny < self.filas and (nx,ny) not in self.obst:
                res.append((nx,ny))
        return res

    def togg_obst(self, n):
        # alterna obstáculo (no deja tocar inicio/fin)
        if n == self.ini or n == self.fin:
            return
        if n in self.obst:
            self.obst.remove(n)
        else:
            self.obst.add(n)

    def fijar_ini(self, n):
        if n in self.obst: return False
        self.ini = n
        return True

    def fijar_fin(self, n):
        if n in self.obst: return False
        self.fin = n
        return True

    def restaurar(self, lista_obst, inicio, fin):
        # restaurar estado desde listas 
        self.obst = set(tuple(x) for x in lista_obst) if lista_obst else set()
        self.ini = tuple(inicio) if inicio is not None else None
        self.fin = tuple(fin) if fin is not None else None

class Buscador:
    # Implementar los algoritmos A* y Voraz.
    def __init__(self, cuad, heur='manhattan', diag=False):
        self.cuad = cuad
        self.diag = bool(diag)
        if heur == 'euclid':
            self.h = h_euclid
        else:
            self.h = h_manhattan

    def _validar(self):
        ini = self.cuad.ini
        fin = self.cuad.fin
        if ini is None or fin is None:
            return False, "Inicio o meta no definidos."
        if not self.cuad.dentro(ini) or not self.cuad.dentro(fin):
            return False, "Inicio o meta fuera del tablero."
        if ini in self.cuad.obst or fin in self.cuad.obst:
            return False, "Inicio o meta están en un obstáculo."
        return True, None

    def reconstruir(self, viene, inicio, fin):
        # reconstruye la ruta desde 'fin' hasta 'inicio' 
        if inicio == fin:
            return [inicio]
        if fin not in viene:
            return []
        ruta = []
        nodo = fin
        while nodo != inicio:
            ruta.append(nodo)
            nodo = viene.get(nodo)
            if nodo is None:
                return []
        ruta.append(inicio)
        ruta.reverse()
        return ruta

    def a_estrella(self):
        ok, err = self._validar()
        if not ok:
            return {"ruta": [], "expandidos": [], "tiempo_busqueda": 0.0, "tiempo_total": 0.0, "error": err}

        inicio = self.cuad.ini
        fin = self.cuad.fin
        t0 = time.time()

        abierto = []
        cont = 0
        g = {inicio: 0.0}
        hmap = {inicio: self.h(inicio, fin)}
        heapq.heappush(abierto, (g[inicio] + hmap[inicio], hmap[inicio], cont, inicio))

        viene = {}
        cerrados = set()
        orden = []
        expandidos = []
        pico_frontera = len(abierto)
        t_loop_end = t0

        while abierto:
            if len(abierto) > pico_frontera:
                pico_frontera = len(abierto)

            _,_,_, actual = heapq.heappop(abierto)
            if actual in cerrados:
                continue
            orden.append(actual)
            expandidos.append(actual)
            if actual == fin:
                t_loop_end = time.time()
                break
            cerrados.add(actual)
            for v in self.cuad.vecinos(actual, diag=self.diag):
                paso = coste_paso(actual, v)
                g_t = g[actual] + paso
                if v in g and g_t >= g[v]:
                    continue
                g[v] = g_t
                hv = self.h(v, fin)
                hmap[v] = hv
                viene[v] = actual
                cont += 1
                heapq.heappush(abierto, (g_t + hv, hv, cont, v))
        else:
            t_loop_end = time.time()

        ruta = self.reconstruir(viene, inicio, fin)
        t_after = time.time()
        return {
            "ruta": ruta,
            "viene_de": viene,
            "g": g,
            "h": hmap,
            "cerrados": cerrados,
            "orden": orden,
            "expandidos": expandidos,
            "tiempo_busqueda": t_loop_end - t0,
            "tiempo_total": t_after - t0,
            "pico_frontera": pico_frontera,
            "closed_size": len(cerrados),
            "error": None
        }

    def voraz(self):
        ok, err = self._validar()
        if not ok:
            return {"ruta": [], "expandidos": [], "tiempo_busqueda": 0.0, "tiempo_total": 0.0, "error": err}

        inicio = self.cuad.ini
        fin = self.cuad.fin
        t0 = time.time()

        heap = []
        cont = 0
        viene = {}
        visit = set()
        orden = []
        expandidos = []
        hmap = {}
        hmap[inicio] = self.h(inicio, fin)
        heapq.heappush(heap, (hmap[inicio], cont, inicio))
        pico_frontera = len(heap)
        t_loop_end = t0

        while heap:
            if len(heap) > pico_frontera:
                pico_frontera = len(heap)

            _,_, actual = heapq.heappop(heap)
            if actual in visit:
                continue
            orden.append(actual)
            expandidos.append(actual)
            if actual == fin:
                t_loop_end = time.time()
                break
            visit.add(actual)
            for v in self.cuad.vecinos(actual, diag=self.diag):
                if v in visit:
                    continue
                hv = self.h(v, fin)
                hmap[v] = hv
                viene[v] = actual
                cont += 1
                heapq.heappush(heap, (hv, cont, v))
        else:
            t_loop_end = time.time()

        ruta = self.reconstruir(viene, inicio, fin)

        # calcular g para la ruta
        g = {}
        if ruta:
            g[ruta[0]] = 0.0
            for a,b in zip(ruta, ruta[1:]):
                g[b] = g[a] + coste_paso(a, b)

        t_after = time.time()
        return {
            "ruta": ruta,
            "viene_de": viene,
            "g": g,
            "h": hmap,
            "cerrados": visit,
            "orden": orden,
            "expandidos": expandidos,
            "tiempo_busqueda": t_loop_end - t0,
            "tiempo_total": t_after - t0,
            "pico_frontera": pico_frontera,
            "closed_size": len(visit),
            "error": None
        }
