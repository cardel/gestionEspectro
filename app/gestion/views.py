from __future__ import annotations

import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied
from django.db import close_old_connections
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import (
    ConsultaBandaForm,
    ConsultaOperadorForm,
    GeneradorForm,
    GeneticoForm,
    IteracionesFormSet,
    RequerimientosFormSet,
    RestriccionesForm,
    SubirEntradaForm,
)
from .models import Asignacion, EntradaXML, Ejecucion, Operador
from .roles import es_administrador
from .servicios import construccion, franjas, genetico, solver, xml_compat
from .servicios.construccion import Geografia, lugar_de
from .servicios.instancia import TIPOS_LUGAR, Instancia, Opciones


def visibles(modelo, usuario):
    """Lo suyo y los ejemplos, que son de todos."""
    return modelo.objects.filter(Q(usuario=usuario) | Q(ejemplo=True))


def _tarjetas_ejemplos(usuario) -> list[Ejecucion]:
    lista = list(Ejecucion.objects.filter(ejemplo=True).order_by("id"))
    for e in lista:
        e.cmp = e.comparacion()
    return lista


@require_GET
def inicio(request):
    contexto = {}
    if request.user.is_authenticated:
        contexto = {
            "total_entradas": EntradaXML.objects.filter(usuario=request.user).count(),
            "total_salidas": Ejecucion.objects.filter(usuario=request.user).count(),
            "total_asignaciones": Asignacion.objects.count(),
            "total_operadores": Operador.objects.count(),
            "ejemplos": _tarjetas_ejemplos(request.user),
        }
    return render(request, "gestion/inicio.html", contexto)


@require_POST
def entrar_demo(request):
    """Cada visitante recibe un usuario propio, sin contraseña ni permisos, para que no vea lo de otros."""
    if not settings.DEMO:
        raise Http404
    if not request.user.is_authenticated:
        usuario = User.objects.create_user(f"visitante-{secrets.token_hex(4)}")
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("gestion:inicio")


def _comprobar_tamano(inst: Instancia) -> None:
    celdas = inst.canales * len(inst.operadores)
    if settings.MAX_CELDAS and celdas > settings.MAX_CELDAS:
        raise ValueError(f"operadores por canales da {celdas} y aquí se admite hasta {settings.MAX_CELDAS}")


def _filas_asignacion(asignaciones) -> list[dict]:
    filas = []
    for asig in asignaciones:
        donde = lugar_de(asig)
        filas.append({
            "operador": asig.operador,
            "rango": asig.canal.rango,
            "canal": asig.canal.numero,
            "nivel": TIPOS_LUGAR.get(donde[0], "?") if donde else "?",
            "lugar": asig.ambito(),
        })
    return filas


def _asignaciones():
    return Asignacion.objects.select_related(
        "operador", "canal__rango__banda", "nacional", "territorial__lugar",
        "departamental__lugar", "municipal__lugar",
    ).order_by("canal__rango_id", "canal__numero")


@require_GET
@login_required
def consultas(request):
    por_banda = ConsultaBandaForm(request.GET if "b-banda" in request.GET else None, prefix="b")
    por_operador = ConsultaOperadorForm(request.GET if "o-operador" in request.GET else None, prefix="o")
    filas = None
    titulo = ""
    if por_banda.is_bound and por_banda.is_valid():
        datos = por_banda.cleaned_data
        lugar = (datos["tipo_lugar"], datos["id_lugar"])
        superiores = set(Geografia().superiores(lugar))
        candidatas = _asignaciones().filter(canal__rango__banda=datos["banda"])
        filas = _filas_asignacion(a for a in candidatas if lugar_de(a) in superiores)
        titulo = f"Asignación en la banda {datos['banda']}"
    elif por_operador.is_bound and por_operador.is_valid():
        operador = por_operador.cleaned_data["operador"]
        filas = _filas_asignacion(_asignaciones().filter(operador=operador))
        titulo = f"Asignación del operador {operador}"
    return render(request, "gestion/consultas.html", {
        "por_banda": por_banda, "por_operador": por_operador, "filas": filas, "titulo": titulo,
    })


@require_http_methods(["GET", "POST"])
@login_required
def generador(request):
    form = GeneradorForm(request.POST or None)
    requerimientos = RequerimientosFormSet(request.POST or None, prefix="req")
    if request.method == "POST" and form.is_valid() and requerimientos.is_valid():
        datos = form.cleaned_data
        rango = datos["rango"]
        pedidos = requerimientos.requerimientos()
        autorizados = set(construccion.operadores_autorizados(rango).values_list("id", flat=True))
        no_autorizados = [Operador.objects.get(pk=o).nombre for o in pedidos if o not in autorizados]
        if no_autorizados:
            messages.error(request, "Operadores sin servicios autorizados en el rango: " + ", ".join(no_autorizados))
        else:
            try:
                inst = construccion.construir(datos["tipo_lugar"], datos["id_lugar"], rango, pedidos)
                _comprobar_tamano(inst)
            except (construccion.ErrorConstruccion, ValueError) as exc:
                messages.error(request, str(exc))
            else:
                entrada = EntradaXML.objects.create(usuario=request.user, nombre=datos["nombre"], datos=inst.a_dict())
                messages.success(request, "Entrada generada y almacenada.")
                return redirect("gestion:entrada", pk=entrada.pk)
    return render(request, "gestion/generador.html", {"form": form, "requerimientos": requerimientos})


@require_http_methods(["GET", "POST"])
@login_required
def entradas(request):
    form = SubirEntradaForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            inst = xml_compat.leer_entrada(form.cleaned_data["archivo"].read())
            _comprobar_tamano(inst)
        except (xml_compat.ErrorXML, ValueError) as exc:
            messages.error(request, f"No se pudo leer la entrada: {exc}")
        else:
            entrada = EntradaXML.objects.create(usuario=request.user, nombre=form.cleaned_data["nombre"], datos=inst.a_dict())
            messages.success(request, "Entrada almacenada.")
            return redirect("gestion:entrada", pk=entrada.pk)
    lista = visibles(EntradaXML, request.user)
    return render(request, "gestion/entradas.html", {"entradas": lista, "form": form})


def _resumen(inst: Instancia) -> dict:
    return {
        "inst": inst,
        "tipo_lugar": TIPOS_LUGAR.get(inst.tipo_lugar, "?"),
        "canales": list(range(1, inst.canales + 1)),
        "matriz": [(o, inst.fila_actual(o)) for o in inst.presentes],
        "requerimientos": [(o, n, inst.maximo_subdivisiones.get(o, 0)) for o, n in inst.requerimientos.items()],
        "franja": franjas.franja(inst, {str(o): inst.fila_actual(o) for o in inst.presentes}),
    }


@require_GET
@login_required
def entrada(request, pk: int):
    obj = get_object_or_404(visibles(EntradaXML, request.user), pk=pk)
    return render(request, "gestion/entrada.html", {"entrada": obj, **_resumen(Instancia.desde_dict(obj.datos))})


def _descarga(contenido: bytes, nombre: str) -> HttpResponse:
    respuesta = HttpResponse(contenido, content_type="application/xml")
    respuesta["Content-Disposition"] = f'attachment; filename="{slugify(nombre) or "archivo"}.xml"'
    return respuesta


@require_GET
@login_required
def entrada_xml(request, pk: int):
    obj = get_object_or_404(visibles(EntradaXML, request.user), pk=pk)
    return _descarga(xml_compat.escribir_entrada(Instancia.desde_dict(obj.datos)), obj.nombre)


@login_required
@require_POST
def entrada_borrar(request, pk: int):
    get_object_or_404(EntradaXML, pk=pk, usuario=request.user).delete()
    messages.success(request, "Entrada eliminada.")
    return redirect("gestion:entradas")


def _correr_iteracion(inst: Instancia, opciones: Opciones, nombre_solver: str) -> tuple[dict | None, str]:
    try:
        return solver.resolver(inst, opciones, solver=nombre_solver), ""
    except (solver.ErrorSolver, ValueError) as exc:
        return None, str(exc)
    finally:
        close_old_connections()


@require_http_methods(["GET", "POST"])
@login_required
def restricciones(request):
    form = RestriccionesForm(request.POST or None, usuario=request.user, initial={"entrada": request.GET.get("entrada")})
    iteraciones = IteracionesFormSet(request.POST or None, prefix="it")
    if request.method == "POST" and form.is_valid() and iteraciones.is_valid():
        datos = form.cleaned_data
        entrada = datos["entrada"]
        inst = Instancia.desde_dict(entrada.datos)
        base = {k: datos[k] for k in ("motor", "estrategia", "peso_bloques", "peso_bloque_libre",
                                       "peso_inutilizados", "tiempo_ms", "soluciones")}
        opciones = [
            Opciones(**base, **{**{"operadores_por_canal": 1}, **it.cleaned_data})
            for it in iteraciones.forms[: datos["iteraciones"]]
        ]
        with ThreadPoolExecutor(max_workers=settings.MAX_ITERACIONES) as grupo:
            resultados = list(grupo.map(lambda o: _correr_iteracion(inst, o, datos["solver"]), opciones))
        creadas = []
        for numero, (op, (resultado, error)) in enumerate(zip(opciones, resultados), start=1):
            creadas.append(Ejecucion.objects.create(
                usuario=request.user, entrada=entrada, nombre=datos["nombre"], aplicativo=Ejecucion.RESTRICCIONES,
                iteracion=numero, instancia=inst.a_dict(), parametros={**asdict(op), "solver": datos["solver"]},
                resultado=resultado, error=error,
            ))
        return redirect("gestion:comparar", ids=",".join(str(e.pk) for e in creadas))
    return render(request, "gestion/restricciones.html", {"form": form, "iteraciones": iteraciones})


@require_http_methods(["GET", "POST"])
@login_required
def aplicativo_genetico(request):
    form = GeneticoForm(request.POST or None, usuario=request.user, initial={"entrada": request.GET.get("entrada")})
    if request.method == "POST" and form.is_valid():
        datos = form.cleaned_data
        inst = Instancia.desde_dict(datos["entrada"].datos)
        parametros = genetico.ParametrosGenetico(**{
            k: datos[k] for k in ("tiempo_ms", "soluciones", "peso_bloques", "peso_bloque_libre",
                                  "peso_inutilizados", "ejecuciones", "poblacion", "cruce", "mutacion")
        })
        try:
            resultado, error = genetico.ejecutar(inst, parametros), ""
        except (genetico.ErrorGenetico, ValueError) as exc:
            resultado, error = None, str(exc)
        ejecucion = Ejecucion.objects.create(
            usuario=request.user, entrada=datos["entrada"], nombre=datos["nombre"], aplicativo=Ejecucion.GENETICO,
            instancia=inst.a_dict(), parametros=asdict(parametros), resultado=resultado, error=error,
        )
        return redirect("gestion:salida", pk=ejecucion.pk)
    return render(request, "gestion/genetico.html", {"form": form})


@require_GET
@login_required
def salidas(request):
    lista = visibles(Ejecucion, request.user)
    filtro = request.GET.get("ver", "")
    if filtro == "ejemplos":
        lista = lista.filter(ejemplo=True)
    elif filtro == "propias":
        lista = lista.filter(ejemplo=False)
    lista = list(lista.order_by("-ejemplo", "id" if filtro == "ejemplos" else "-creada", "iteracion"))
    for s in lista:
        s.cmp = s.comparacion() if s.ejemplo else None
    return render(request, "gestion/salidas.html", {"salidas": lista, "filtro": filtro})


@require_GET
@login_required
def comparar(request, ids: str):
    try:
        claves = [int(i) for i in ids.split(",")][: settings.MAX_ITERACIONES]
    except ValueError as exc:
        raise PermissionDenied from exc
    lista = list(visibles(Ejecucion, request.user).filter(pk__in=claves).order_by("iteracion"))
    return render(request, "gestion/comparar.html", {"salidas": lista})


@require_GET
@login_required
def salida(request, pk: int):
    obj = get_object_or_404(visibles(Ejecucion, request.user), pk=pk)
    try:
        indice = int(request.GET.get("solucion", 0))
    except ValueError:
        indice = 0
    soluciones = obj.soluciones
    elegida = soluciones[indice] if 0 <= indice < len(soluciones) else None
    inst = Instancia.desde_dict(obj.instancia)
    return render(request, "gestion/salida.html", {
        "salida": obj,
        "elegida": elegida,
        "indice": indice,
        "canales": list(range(1, inst.canales + 1)),
        "puede_actualizar": es_administrador(request.user) and not obj.ejemplo,
        "ligada": construccion.ligada_a_la_base(inst),
        "tipo_lugar": TIPOS_LUGAR.get(inst.tipo_lugar, "?"),
        "franja": franjas.franja(inst, elegida["asignacion"]) if elegida else None,
        "instancia": inst,
        "comparacion": obj.comparacion() if obj.ejemplo else None,
    })


@require_GET
@login_required
def salida_xml(request, pk: int):
    obj = get_object_or_404(visibles(Ejecucion, request.user), pk=pk)
    if not obj.resultado:
        messages.error(request, "La ejecución no produjo salida.")
        return redirect("gestion:salida", pk=pk)
    return _descarga(xml_compat.escribir_salida(obj.resultado), f"{obj.nombre}-it{obj.iteracion}")


@login_required
@require_POST
def salida_borrar(request, pk: int):
    get_object_or_404(Ejecucion, pk=pk, usuario=request.user).delete()
    messages.success(request, "Salida eliminada.")
    return redirect("gestion:salidas")


@login_required
@require_POST
def actualizar_base(request, pk: int):
    if not es_administrador(request.user):
        raise PermissionDenied("Usted no tiene permisos para actualizar la base de datos.")
    obj = get_object_or_404(Ejecucion, pk=pk, usuario=request.user)
    try:
        indice = int(request.POST.get("solucion", "0"))
        solucion = obj.soluciones[indice]
    except (ValueError, IndexError):
        messages.error(request, "Solución no válida.")
        return redirect("gestion:salida", pk=pk)
    if solucion.get("violaciones"):
        messages.error(request, "La solución infringe restricciones y no se puede llevar a la base.")
        return redirect("gestion:salida", pk=pk)
    try:
        insertadas = construccion.aplicar_solucion(Instancia.desde_dict(obj.instancia), solucion["asignacion"])
    except (construccion.ErrorConstruccion, ValueError) as exc:
        messages.error(request, str(exc))
    else:
        messages.success(request, f"Base actualizada: {insertadas} asignaciones nuevas.")
    return redirect("gestion:salida", pk=pk)
