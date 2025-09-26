# main.py

import pygame
import math
import time
import json
import os
from datetime import datetime

from inteligencia import Cuad, Buscador, costo_ruta

# constantes 
TAM_BASE = 28
COLS = 30
FILAS = 20
BARRA_LATERAL = 300
FPS = 60

COLOR_TEXTO = (230,230,230)
COLOR_TEXTO_DIM = (160,160,160)
COLOR_FONDO = (30,30,32)
COLOR_CELDA = (18,18,18)
COLOR_OBST = (90,90,90)
COLOR_INICIO = (70,180,80)
COLOR_META = (200,60,60)
COLOR_CAMINO = (220,180,60)
COLOR_FLECHA = (90,170,200)
COLOR_PANEL = (40,40,44)
COLOR_BORDE = (80,80,86)
SEMI = (0,0,0,180)

COLOR_EXPANDIDO = (60,60,100)
COLOR_VISITADO = (45,100,100)

HIST_FILE = "historial.json"

# funciones de historial 
def cargar_historial():
    if not os.path.exists(HIST_FILE):
        return []
    try:
        with open(HIST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def guardar_historial_entry(entry):
    lista = cargar_historial()
    lista.append(entry)
    try:
        with open(HIST_FILE, "w", encoding="utf-8") as f:
            json.dump(lista, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Error al guardar historial:", e)

def crear_entrada(resultado, cuad, metodo, heuristica):
    ahora = datetime.now().isoformat()
    ruta = resultado.get("ruta", [])
    nodos_exp = resultado.get("expandidos", [])
    tiempo_busq = resultado.get("tiempo_busqueda", resultado.get("tiempo", 0.0))
    tiempo_total = resultado.get("tiempo_total", resultado.get("tiempo", tiempo_busq))
    gmap = resultado.get("g", {})
    costo = None
    if gmap and ruta:
        ultimo = ruta[-1]
        costo = gmap.get(ultimo, None)
    if costo is None and ruta:
        costo = float(costo_ruta(ruta))
    return {
        "fecha": ahora,
        "algoritmo": metodo,
        "heuristica": heuristica,
        "inicio": list(cuad.ini) if cuad.ini is not None else None,
        "fin": list(cuad.fin) if cuad.fin is not None else None,
        "obstaculos": [list(x) for x in list(cuad.obst)],
        "ruta": [list(x) for x in ruta],
        "nodos_expandidos": len(nodos_exp),
        "longitud": len(ruta),
        "costo": costo,
        "tiempo_busqueda": tiempo_busq,
        "tiempo_total": tiempo_total,
        "pico_frontera": resultado.get("pico_frontera", None),
        "closed_size": resultado.get("closed_size", None)
    }

def dibuja_flecha(surf, a_px, b_px, color, ancho=2):
    pygame.draw.line(surf, color, a_px, b_px, ancho)
    dx = b_px[0] - a_px[0]
    dy = b_px[1] - a_px[1]
    ang = math.atan2(dy, dx)
    tam = max(6, ancho*4)
    izq = (b_px[0] - tam*math.cos(ang - math.pi/6), b_px[1] - tam*math.sin(ang - math.pi/6))
    der = (b_px[0] - tam*math.cos(ang + math.pi/6), b_px[1] - tam*math.sin(ang + math.pi/6))
    pygame.draw.polygon(surf, color, [b_px, izq, der])

def ruta_lista_a_tuplas(ruta):
    return [tuple(n) for n in ruta]

def main():
    pygame.init()

    zoom = 1.0
    min_z = 0.5
    max_z = 3.0

    def crea_pant(zoom_val):
        cel = int(TAM_BASE * zoom_val)
        ancho = cel * COLS + BARRA_LATERAL
        alto = cel * FILAS
        return pygame.display.set_mode((ancho, alto)), cel, ancho, alto

    pantalla, cel_size, ancho_v, alto_v = crea_pant(zoom)
    pygame.display.set_caption("A* vs Voraz - Simulación (simple)")
    reloj = pygame.time.Clock()
    fuente = pygame.font.SysFont("arial", 16)
    fuente_peq = pygame.font.SysFont("arial", 12)
    fuente_big = pygame.font.SysFont("arial", 20)

    cuad = Cuad(COLS, FILAS)

    herramienta = "obstaculo"
    algoritmo = "A*"
    heur = "manhattan"
    flechas = True
    etiquetas = False
    diag = False
    vel = 50.0

    resultado = None
    anim = False
    pos_anim = None
    ind_anim = 0
    t_anim = 0.0
    arrastrando = False

    ver_panel = False
    popup_no = False
    scroll_exp = 0
    scroll_cam = 0

    ver_hist = False
    hist_page = 0
    hist_por_pagina = 10

    overlay = {"header_h": 116}

    run = True
    while run:
        dt = reloj.tick(FPS) / 1000.0
        fuente_peq = pygame.font.SysFont("arial", max(10, int(12 * zoom)))

        ayuda = [
            "Teclas:",
            "1: A*   2: Voraz",
            "Heuristica: h",
            "o: obstáculo  i: inicio  g: final",
            "space: ejecutar  r: reiniciar",
            "↑/↓ : velocidad",
            "f: flechas  t: etiquetas",
            "←/→ : zoom"
        ]
        help_y0 = 200
        boton_x_rel = 8
        boton_y_rel = help_y0 + len(ayuda)*18 + 16
        boton_w, boton_h = 220, 36
        x_lat = COLS * cel_size + 8
        bx = x_lat + boton_x_rel
        by = boton_y_rel
        boton_rect = pygame.Rect(bx, by, boton_w, boton_h)
        hist_btn = pygame.Rect(bx, by + boton_h + 8, boton_w, boton_h)

        ox = 30; oy = 40
        ow = ancho_v - 60
        oh = alto_v - 80
        cerrar_w, cerrar_h = 120, 30
        cerrar_x = ox + ow - cerrar_w - 20
        cerrar_y = oy + 16
        cerrar_rect = pygame.Rect(cerrar_x, cerrar_y, cerrar_w, cerrar_h)

        # ---- calcular layout del overlay si está visible ----
        if ver_panel:
            if resultado:
                metodo = algoritmo
                ruta = resultado.get("ruta", [])
                prof = max(0, len(ruta)-1) if ruta else 0
                coste_acc = "1"
                costo = None
                gmap = resultado.get("g", {})
                if gmap and ruta:
                    costo = gmap.get(ruta[-1], None)
                if costo is None and ruta:
                    costo = costo_ruta(ruta)

                nodos_exp = len(resultado.get("expandidos", []))
                pico = resultado.get("pico_frontera", resultado.get("pico", 0))
                closed_est = resultado.get("closed_size", len(resultado.get("cerrados", [])))
                t_busq = resultado.get("tiempo_busqueda", resultado.get("tiempo", 0.0))
                t_total = resultado.get("tiempo_total", resultado.get("tiempo", t_busq))
                optimo = "SI" if metodo == "A*" else "NO"

                resumen = [
                    f"Método: {metodo}",
                    f"Profundidad (movimientos): {prof}",
                    f"Coste por acción: {coste_acc}",
                    f"Coste total del camino: {costo:.3f}" if costo is not None else "Coste total del camino: -",
                    f"Nodos expandidos: {nodos_exp}",
                    f"Pico frontera: {pico}",
                    f"Tamaño estimado: {closed_est}",
                    f"Tiempo búsqueda: {t_busq:.6f}",
                    f"Tiempo total: {t_total:.6f}",
                    f"ÓPTIMO: {optimo}"
                ]
            else:
                resumen = ["No hay resultados: presiona SPACE"]

            linea_h = max(18, int(16 * zoom))
            pad = 12
            header_h = pad + len(resumen)*(linea_h+2) + 12
            header_h = max(80, header_h)
            header_h = min(header_h, oh - 120)

            ex_x = ox + 16
            ex_y = oy + header_h + 16
            ex_w = ow - 64
            espacio = oy + oh - ex_y - 24
            ex_h = max(64, espacio // 2)
            cam_x = ex_x
            cam_y = ex_y + ex_h + 16
            cam_w = ex_w
            cam_h = max(64, espacio - ex_h - 16)

            overlay.update({
                "header_h": header_h,
                "ex_x": ex_x, "ex_y": ex_y, "ex_w": ex_w, "ex_h": ex_h,
                "cam_x": cam_x, "cam_y": cam_y, "cam_w": cam_w, "cam_h": cam_h,
                "resumen": resumen, "linea_h": linea_h
            })
        else:
            # valores por defecto para evitar errores
            overlay.update({
                "header_h": 116,
                "ex_x": ox+16, "ex_y": oy+120, "ex_w": ow-64, "ex_h": (oh-260)//2,
                "cam_x": ox+16, "cam_y": oy+120+(oh-260)//2+20, "cam_w": ow-64, "cam_h": (oh-260)//2,
                "resumen": [], "linea_h": 18
            })

        # ---- eventos ----
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                run = False

            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_RIGHT:
                    n = min(max_z, zoom + 0.1)
                    if abs(n-zoom) > 1e-6:
                        zoom = n
                        pantalla, cel_size, ancho_v, alto_v = crea_pant(zoom)
                elif ev.key == pygame.K_LEFT:
                    n = max(min_z, zoom - 0.1)
                    if abs(n-zoom) > 1e-6:
                        zoom = n
                        pantalla, cel_size, ancho_v, alto_v = crea_pant(zoom)

            if ev.type == pygame.MOUSEWHEEL:
                mx,my = pygame.mouse.get_pos()
                ex_x = overlay["ex_x"]; ex_y = overlay["ex_y"]; ex_w = overlay["ex_w"]; ex_h = overlay["ex_h"]
                cam_x = overlay["cam_x"]; cam_y = overlay["cam_y"]; cam_w = overlay["cam_w"]; cam_h = overlay["cam_h"]
                if ver_panel:
                    if ex_x <= mx <= ex_x + ex_w and ex_y <= my <= ex_y + ex_h:
                        scroll_exp = max(0, scroll_exp - ev.y*20)
                        continue
                    if cam_x <= mx <= cam_x + cam_w and cam_y <= my <= cam_y + cam_h:
                        scroll_cam = max(0, scroll_cam - ev.y*20)
                        continue
                if ver_hist:
                    hist_page = max(0, hist_page - ev.y)
                    continue

            if ev.type == pygame.MOUSEBUTTONDOWN:
                mx,my = pygame.mouse.get_pos()

                if popup_no:
                    ok_w, ok_h = 220, 36
                    ok_x = (ancho_v - ok_w)//2
                    ok_y = (alto_v//2) + 40
                    if ok_x <= mx <= ok_x + ok_w and ok_y <= my <= ok_y + ok_h:
                        popup_no = False
                    continue

                if ver_panel and cerrar_rect.collidepoint(mx, my):
                    ver_panel = False
                    continue
                if ver_hist and cerrar_rect.collidepoint(mx, my):
                    ver_hist = False
                    continue

                if mx >= cel_size * COLS:
                    if boton_rect.collidepoint(mx, my):
                        ver_panel = not ver_panel
                        if ver_panel:
                            scroll_exp = 0; scroll_cam = 0
                        continue
                    if hist_btn.collidepoint(mx, my):
                        ver_hist = not ver_hist
                        hist_page = 0
                        continue
                    continue

                if mx < cel_size * COLS:
                    cx = mx // cel_size
                    cy = my // cel_size
                    cel = (cx,cy)
                    if ev.button == 1:
                        if herramienta == "inicio":
                            cuad.fijar_ini(cel)
                        elif herramienta == "final":
                            cuad.fijar_fin(cel)
                        elif herramienta == "obstaculo":
                            cuad.togg_obst(cel)
                            arrastrando = True
                    elif ev.button == 3:
                        if cel in cuad.obst:
                            cuad.obst.remove(cel)
                        elif cel == cuad.ini:
                            cuad.ini = None
                        elif cel == cuad.fin:
                            cuad.fin = None

            elif ev.type == pygame.MOUSEBUTTONUP:
                arrastrando = False

            elif ev.type == pygame.MOUSEMOTION and arrastrando:
                mx,my = pygame.mouse.get_pos()
                if mx < cel_size * COLS:
                    cx = mx // cel_size
                    cy = my // cel_size
                    cel = (cx,cy)
                    if herramienta == "obstaculo" and cel != cuad.ini and cel != cuad.fin:
                        cuad.obst.add(cel)

            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_1:
                    algoritmo = "A*"
                elif ev.key == pygame.K_2:
                    algoritmo = "Voraz"
                elif ev.key == pygame.K_o:
                    herramienta = "obstaculo"
                elif ev.key == pygame.K_i:
                    herramienta = "inicio"
                elif ev.key == pygame.K_g:
                    herramienta = "final"
                elif ev.key == pygame.K_h:
                    heur = "euclid" if heur == "manhattan" else "manhattan"
                elif ev.key == pygame.K_SPACE:
                    busc = Buscador(cuad, heur, diag)
                    if algoritmo == "A*":
                        resultado = busc.a_estrella()
                    else:
                        resultado = busc.voraz()

                    anim = False
                    ind_anim = 0
                    pos_anim = None
                    t_anim = 0.0

                    if resultado is None or resultado.get("error"):
                        popup_no = True
                    elif not resultado.get("ruta"):
                        popup_no = True
                    else:
                        if (("g" not in resultado or not resultado.get("g")) and resultado.get("ruta")):
                            ruta_tmp = resultado["ruta"]
                            ruta_tmp_t = [tuple(n) for n in ruta_tmp]
                            resultado["ruta"] = ruta_tmp_t
                            resultado["g"] = {}
                            resultado["g"][ruta_tmp_t[0]] = 0.0
                            for a,b in zip(ruta_tmp_t, ruta_tmp_t[1:]):
                                paso = math.sqrt(2) if abs(a[0]-b[0])==1 and abs(a[1]-b[1])==1 else 1.0
                                resultado["g"][b] = resultado["g"].get(a, 0.0) + paso
                        else:
                            if resultado.get("ruta"):
                                resultado["ruta"] = [tuple(n) for n in resultado["ruta"]]

                        # guardar historial
                        entrada = crear_entrada(resultado, cuad, algoritmo, heur)
                        guardar_historial_entry(entrada)

                        anim = True
                        ind_anim = 0
                        cx,cy = resultado["ruta"][0]
                        pos_anim = (cx * cel_size + cel_size//2, cy * cel_size + cel_size//2)

                elif ev.key == pygame.K_r:
                    resultado = None
                    anim = False
                elif ev.key == pygame.K_UP:
                    vel = min(120.0, vel + 1.0)
                elif ev.key == pygame.K_DOWN:
                    vel = max(0.5, vel - 1.0)
                elif ev.key == pygame.K_f:
                    flechas = not flechas
                elif ev.key == pygame.K_t:
                    etiquetas = not etiquetas
                elif ev.key == pygame.K_q:
                    ver_panel = False
                    popup_no = False

        # cargar historial
        if ver_hist:
            mx,my = pygame.mouse.get_pos()
            if pygame.mouse.get_pressed()[0]:
                hist = cargar_historial()
                start = hist_page * hist_por_pagina
                end = min(len(hist), start + hist_por_pagina)
                list_x = ox + 20
                list_y = oy + 80
                line_h = 28
                for idx, i in enumerate(range(start, end)):
                    row_y = list_y + idx * line_h
                    carga_rect = pygame.Rect(ox + ow - 140, row_y, 100, line_h - 6)
                    if carga_rect.collidepoint(mx, my):
                        entry = hist[i]
                        cuad.restaurar(entry.get("obstaculos", []), entry.get("inicio"), entry.get("fin"))
                        ruta_cargada = ruta_lista_a_tuplas(entry.get("ruta", []))
                        resultado = {"ruta": ruta_cargada, "g": {}, "h": {}, "expandidos": []}
                        if resultado["ruta"]:
                            gmap = {}
                            gmap[resultado["ruta"][0]] = 0.0
                            for a,b in zip(resultado["ruta"], resultado["ruta"][1:]):
                                paso = math.sqrt(2) if abs(a[0]-b[0])==1 and abs(a[1]-b[1])==1 else 1.0
                                gmap[b] = gmap[a] + paso
                            resultado["g"] = gmap
                        ver_hist = False
                        anim = True
                        ind_anim = 0
                        if resultado.get("ruta"):
                            cx,cy = resultado["ruta"][0]
                            pos_anim = (cx * cel_size + cel_size//2, cy * cel_size + cel_size//2)
                        break

        # animación del agente
        if anim and resultado and resultado.get("ruta"):
            ruta = resultado["ruta"]
            if ind_anim < len(ruta) - 1:
                a = ruta[ind_anim]; b = ruta[ind_anim+1]
                a_px = (a[0]*cel_size + cel_size//2, a[1]*cel_size + cel_size//2)
                b_px = (b[0]*cel_size + cel_size//2, b[1]*cel_size + cel_size//2)
                dist = math.hypot(b_px[0]-a_px[0], b_px[1]-a_px[1])
                if dist == 0:
                    ind_anim += 1
                else:
                    need = (cel_size / vel)
                    t_anim += dt
                    t = min(1.0, t_anim / need)
                    pos_anim = (a_px[0] + (b_px[0]-a_px[0])*t, a_px[1] + (b_px[1]-a_px[1])*t)
                    if t >= 1.0 - 1e-6:
                        ind_anim += 1
                        t_anim = 0.0
            else:
                anim = False

        pantalla.fill(COLOR_FONDO)
        area = pygame.Rect(0,0, cel_size * COLS, cel_size * FILAS)
        pygame.draw.rect(pantalla, (0,0,0), area)

        for x in range(COLS):
            for y in range(FILAS):
                rect = pygame.Rect(x*cel_size+1, y*cel_size+1, cel_size-2, cel_size-2)
                pygame.draw.rect(pantalla, COLOR_CELDA, rect)

        for (ox2,oy2) in cuad.obst:
            rect = pygame.Rect(ox2*cel_size+2, oy2*cel_size+2, cel_size-4, cel_size-4)
            pygame.draw.rect(pantalla, COLOR_OBST, rect)

        # mostrar exploración
        if resultado:
            exp = resultado.get("expandidos", [])
            for n in exp:
                cx,cy = n
                rect = pygame.Rect(cx*cel_size+4, cy*cel_size+4, cel_size-8, cel_size-8)
                pygame.draw.rect(pantalla, COLOR_EXPANDIDO, rect)
            for n in resultado.get("orden", []):
                cx,cy = n
                rect = pygame.Rect(cx*cel_size+6, cy*cel_size+6, cel_size-12, cel_size-12)
                pygame.draw.rect(pantalla, COLOR_VISITADO, rect)

        if flechas and resultado:
            viene = resultado.get("viene_de", {})
            for nodo, padre in viene.items():
                if not padre: continue
                nx,ny = nodo
                pxn,pyn = padre
                a_px = (nx*cel_size + cel_size//2, ny*cel_size + cel_size//2)
                b_px = (pxn*cel_size + cel_size//2, pyn*cel_size + cel_size//2)
                dibuja_flecha(pantalla, a_px, b_px, COLOR_FLECHA, ancho=max(1, int(2*zoom)))

        if resultado and resultado.get("ruta"):
            ruta = resultado["ruta"]
            for i in range(len(ruta)-1):
                a = ruta[i]; b = ruta[i+1]
                ap = (a[0]*cel_size + cel_size//2, a[1]*cel_size + cel_size//2)
                bp = (b[0]*cel_size + cel_size//2, b[1]*cel_size + cel_size//2)
                pygame.draw.line(pantalla, COLOR_CAMINO, ap, bp, max(1, int(4*zoom)))
            for p in ruta:
                px = (p[0]*cel_size + cel_size//2, p[1]*cel_size + cel_size//2)
                pygame.draw.circle(pantalla, COLOR_CAMINO, px, max(2, int(cel_size//6)))

        if cuad.ini:
            s_px = (cuad.ini[0]*cel_size + cel_size//2, cuad.ini[1]*cel_size + cel_size//2)
            pygame.draw.circle(pantalla, COLOR_INICIO, s_px, max(4, int(cel_size//2 - 4)))
        if cuad.fin:
            g_px = (cuad.fin[0]*cel_size + cel_size//2, cuad.fin[1]*cel_size + cel_size//2)
            pygame.draw.rect(pantalla, COLOR_META, (g_px[0]-cel_size//2+4, g_px[1]-cel_size//2+4, cel_size-8, cel_size-8))

        if etiquetas and resultado:
            gmap = resultado.get("g", {})
            hmap = resultado.get("h", {})
            expset = set(resultado.get("expandidos", []))
            rset = set(resultado.get("ruta", []))
            nodes = set(list(gmap.keys()) + list(hmap.keys()) + list(expset) + list(rset))
            for n in nodes:
                x,y = n
                px = x * cel_size
                py = y * cel_size
                gv = gmap.get(n, None)
                hv = hmap.get(n, None)
                fv = None
                if gv is not None and hv is not None:
                    fv = gv + hv
                s = pygame.Surface((cel_size-8, min(cel_size-6, int(16*zoom)+4)), pygame.SRCALPHA)
                s.fill((0,0,0,120))
                pantalla.blit(s, (px+4, py+2))
                ty = py + 2
                if gv is not None:
                    pantalla.blit(fuente_peq.render(f"g:{int(gv)}", True, COLOR_TEXTO), (px+6, ty)); ty += int(12 * zoom)
                if hv is not None:
                    pantalla.blit(fuente_peq.render(f"h:{hv:.1f}", True, COLOR_TEXTO), (px+6, ty)); ty += int(12 * zoom)
                if fv is not None:
                    pantalla.blit(fuente_peq.render(f"f:{fv:.1f}", True, COLOR_TEXTO), (px+6, ty)); ty += int(12 * zoom)

        if pos_anim:
            pygame.draw.circle(pantalla, COLOR_INICIO, (int(pos_anim[0]), int(pos_anim[1])), max(2, int(cel_size//3)))

        for x in range(COLS+1):
            pygame.draw.line(pantalla, (20,20,40), (x*cel_size,0),(x*cel_size,FILAS*cel_size),1)
        for y in range(FILAS+1):
            pygame.draw.line(pantalla, (20,20,40), (0,y*cel_size),(COLS*cel_size,y*cel_size),1)

        # panel lateral
        x_lat = COLS * cel_size + 8
        pygame.draw.rect(pantalla, COLOR_PANEL, (x_lat-8, 0, BARRA_LATERAL, alto_v))
        pantalla.blit(fuente_big.render("Controles / Herramienta.", True, COLOR_TEXTO), (x_lat, 8))
        pantalla.blit(fuente.render(f"Algoritmo: {algoritmo}", True, COLOR_TEXTO), (x_lat, 40))
        pantalla.blit(fuente.render(f"Heurística: {heur}", True, COLOR_TEXTO), (x_lat, 62))
        pantalla.blit(fuente.render(f"Herramienta.: {herramienta}", True, COLOR_TEXTO), (x_lat, 84))
        pantalla.blit(fuente.render(f"Flechas (f): {flechas}", True, COLOR_TEXTO), (x_lat, 106))
        pantalla.blit(fuente.render(f"Etiquetas (t): {etiquetas}", True, COLOR_TEXTO), (x_lat, 128))
        pantalla.blit(fuente.render(f"Velocidad (↑/↓): {vel:.1f} c/s", True, COLOR_TEXTO), (x_lat, 150))
        pantalla.blit(fuente.render(f"Zoom (←/→): {zoom:.1f}x", True, COLOR_TEXTO), (x_lat, 170))

        for i,ln in enumerate(ayuda):
            pantalla.blit(fuente.render(ln, True, COLOR_TEXTO_DIM), (x_lat, help_y0 + i*18))

        pygame.draw.rect(pantalla, COLOR_FLECHA, boton_rect)
        pantalla.blit(fuente.render("Resultados", True, COLOR_TEXTO), (boton_rect.x + 10, boton_rect.y + 8))
        pygame.draw.rect(pantalla, (70,70,100), hist_btn)
        pantalla.blit(fuente.render("Historial", True, COLOR_TEXTO), (hist_btn.x + 10, hist_btn.y + 8))

        # overlay resultados
        if ver_panel:
            s = pygame.Surface((overlay["ex_w"] + 64, overlay["header_h"] + 200), pygame.SRCALPHA)  # fondo semi
            s.fill(SEMI)
            pantalla.blit(s, (ox, oy))
            pygame.draw.rect(pantalla, COLOR_BORDE, (ox, oy, ow, oh), 2)

            ex_x = overlay["ex_x"]; ex_y = overlay["ex_y"]; ex_w = overlay["ex_w"]; ex_h = overlay["ex_h"]
            cam_x = overlay["cam_x"]; cam_y = overlay["cam_y"]; cam_w = overlay["cam_w"]; cam_h = overlay["cam_h"]
            resumen = overlay["resumen"]; linea_h = overlay["linea_h"]

            # caja expandidos
            pygame.draw.rect(pantalla, COLOR_PANEL, (ex_x, ex_y, ex_w, ex_h))
            pygame.draw.rect(pantalla, COLOR_BORDE, (ex_x, ex_y, ex_w, ex_h), 2)
            pantalla.blit(fuente.render("Estados expandidos (orden):", True, COLOR_TEXTO), (ex_x + 6, ex_y + 6))

            if resultado:
                lista_exp = [f"{i:5d}: {n}" for i,n in enumerate(resultado.get("expandidos", []))]
            else:
                lista_exp = ["(vacío)"]

            vis_h = ex_h - 32
            sp = scroll_exp
            max_s = max(0, len(lista_exp)*linea_h - vis_h)
            if sp > max_s: sp = max_s
            surf_ex = pygame.Surface((ex_w - 12, max(len(lista_exp)*linea_h, vis_h)), pygame.SRCALPHA)
            surf_ex.fill((0,0,0,0))
            for idx,ln in enumerate(lista_exp):
                surf_ex.blit(fuente_peq.render(ln, True, COLOR_TEXTO), (0, idx*linea_h))
            pantalla.blit(surf_ex, (ex_x + 6, ex_y + 28), area=pygame.Rect(0, sp, ex_w - 12, vis_h))

            # caja camino
            pygame.draw.rect(pantalla, COLOR_PANEL, (cam_x, cam_y, cam_w, cam_h))
            pygame.draw.rect(pantalla, COLOR_BORDE, (cam_x, cam_y, cam_w, cam_h), 2)
            pantalla.blit(fuente.render("Camino (nodos):", True, COLOR_TEXTO), (cam_x + 6, cam_y + 6))

            if resultado and resultado.get("ruta"):
                lista_cam = [f"{i:3d}: {n}" for i,n in enumerate(resultado["ruta"])]
            else:
                lista_cam = ["(no hay camino)"]

            vis_h2 = cam_h - 32
            spc = scroll_cam
            max_sc = max(0, len(lista_cam)*linea_h - vis_h2)
            if spc > max_sc: spc = max_sc
            surf_cam = pygame.Surface((cam_w - 12, max(len(lista_cam)*linea_h, vis_h2)), pygame.SRCALPHA)
            surf_cam.fill((0,0,0,0))
            for idx,ln in enumerate(lista_cam):
                surf_cam.blit(fuente_peq.render(ln, True, COLOR_TEXTO), (0, idx*linea_h))
            pantalla.blit(surf_cam, (cam_x + 6, cam_y + 28), area=pygame.Rect(0, spc, cam_w - 12, vis_h2))

            # header encima para que no tape texto
            header_rect = (ox + 8, oy + 8, ow - 16, overlay["header_h"])
            pygame.draw.rect(pantalla, COLOR_PANEL, header_rect)
            pygame.draw.rect(pantalla, COLOR_BORDE, header_rect, 1)

            iy = oy + 12 + 6
            pantalla.blit(fuente_big.render("Resultados", True, COLOR_TEXTO), (ox + 16, iy - 6))
            iy += 28
            for ln in resumen:
                pantalla.blit(fuente.render(ln, True, COLOR_TEXTO), (ox + 24, iy))
                iy += (linea_h + 2)

            pygame.draw.rect(pantalla, (160,40,40), cerrar_rect)
            pantalla.blit(fuente.render("Cerrar", True, COLOR_TEXTO), (cerrar_rect.x + 12, cerrar_rect.y + 6))

        # overlay historial
        if ver_hist:
            overlay_s = pygame.Surface((ow, oh), pygame.SRCALPHA)
            overlay_s.fill((0,0,0,200))
            pantalla.blit(overlay_s, (ox, oy))
            pygame.draw.rect(pantalla, COLOR_BORDE, (ox, oy, ow, oh), 2)
            pantalla.blit(fuente_big.render("Historial de Ejecuciones", True, COLOR_TEXTO), (ox + 16, oy + 12))

            hist = cargar_historial()
            start = hist_page * hist_por_pagina
            end = min(len(hist), start + hist_por_pagina)
            list_x = ox + 20
            list_y = oy + 80
            line_h = 28
            for idx, i in enumerate(range(start, end)):
                entry = hist[i]
                row_y = list_y + idx * line_h
                txt = f"{i:3d} | {entry.get('fecha','')[:19]} | {entry.get('algoritmo')} | len:{entry.get('longitud',0)} | nodos:{entry.get('nodos_expandidos',0)} | t:{entry.get('tiempo_busqueda',0.0):.6f}s"
                pantalla.blit(fuente_peq.render(txt, True, COLOR_TEXTO), (list_x, row_y))
                carga_rect = pygame.Rect(ox + ow - 140, row_y, 100, line_h - 6)
                pygame.draw.rect(pantalla, (80,120,80), carga_rect)
                pantalla.blit(fuente_peq.render("Cargar", True, COLOR_TEXTO), (carga_rect.x + 12, carga_rect.y + 4))

            pagina_text = f"Página {hist_page+1} / {max(1, (len(hist)+hist_por_pagina-1)//hist_por_pagina)}"
            pantalla.blit(fuente_peq.render(pagina_text, True, COLOR_TEXTO_DIM), (ox + 20, oy + oh - 36))
            pygame.draw.rect(pantalla, (100,60,60), cerrar_rect)
            pantalla.blit(fuente_peq.render("Cerrar", True, COLOR_TEXTO), (cerrar_rect.x + 12, cerrar_rect.y + 6))

        # popup
        if popup_no:
            pw, ph = 520, 140
            px = (ancho_v - pw)//2
            py = (alto_v - ph)//2
            pop = pygame.Surface((pw, ph), pygame.SRCALPHA)
            pop.fill(SEMI)
            pantalla.blit(pop, (px, py))
            pantalla.blit(fuente_big.render("Atención", True, COLOR_TEXTO), (px + 20, py + 12))
            msg = "No se puede encontrar un camino: verifica inicio/meta/obstáculos."
            pantalla.blit(fuente.render(msg, True, COLOR_TEXTO), (px + 20, py + 56))
            ok_w, ok_h = 220, 36
            ok_x = (ancho_v - ok_w)//2
            ok_y = py + 80
            ok_rect = pygame.Rect(ok_x, ok_y, ok_w, ok_h)
            pygame.draw.rect(pantalla, COLOR_FLECHA, ok_rect)
            pantalla.blit(fuente.render("Cerrar", True, COLOR_TEXTO), (ok_x + 30, ok_y + 8))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
