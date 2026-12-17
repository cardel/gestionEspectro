"""Lectura y escritura de los XML de entrada y salida del aplicativo de 2012 (capitulo 5)."""

from __future__ import annotations

from xml.etree.ElementTree import Element, SubElement, tostring

from defusedxml.ElementTree import fromstring

from .instancia import Instancia


class ErrorXML(ValueError):
    pass


def _entero(nodo) -> int:
    if nodo is None or nodo.text is None:
        raise ErrorXML("Falta un valor entero")
    try:
        return int(nodo.text.strip())
    except ValueError as exc:
        raise ErrorXML(f"Valor no entero: {nodo.text.strip()!r}") from exc


def _lista(entry) -> list[int]:
    lista = entry.find("list")
    if lista is None:
        return []
    return [_entero(i) for i in lista.findall("i")]


def _pares(entry) -> dict[int, int]:
    pares: dict[int, int] = {}
    for item in entry.findall("./tuple/i/entry"):
        pares[int(item.get("key"))] = _entero(item.find("i"))
    return pares


def _matriz(entry) -> dict[int, list[int]]:
    filas: dict[int, list[int]] = {}
    for item in entry.findall("./tuple/i/entry"):
        filas[int(item.get("key"))] = [_entero(i) for i in item.findall("./i/list/i")]
    return filas


LLAVES = {
    "GeograficAssignationType", "GeograficAssignationID", "FrequencyBand", "FrequencyRank",
    "NumberChannels", "NumberPresentOperators", "NumberOfOperatorWithRequirements",
    "ChannelSeparation", "PresentOperators", "OperatorsWithRequeriments", "Requeriments",
    "MaxAssignationsSubDivision", "ChannelAssignInDivisions", "ReservedChannels",
    "DisabledChannels", "ChannelAssignation", "MaxChannelAssignationByOperator",
}


def leer_entrada(texto: str | bytes) -> Instancia:
    try:
        raiz = fromstring(texto)
    except Exception as exc:
        raise ErrorXML(f"XML mal formado: {exc}") from exc
    entradas = {}
    for entry in raiz.findall("./dict/entry"):
        llave = entry.get("key")
        if llave not in LLAVES:
            raise ErrorXML(f"Llave desconocida: {llave}")
        entradas[llave] = entry
    faltan = {"NumberChannels", "ChannelSeparation", "MaxChannelAssignationByOperator"} - entradas.keys()
    if faltan:
        raise ErrorXML("Faltan llaves: " + ", ".join(sorted(faltan)))

    def escalar(llave: str, defecto: int = 0) -> int:
        return _entero(entradas[llave].find("i")) if llave in entradas else defecto

    def lista(llave: str) -> list[int]:
        return _lista(entradas[llave]) if llave in entradas else []

    solicitantes = lista("OperatorsWithRequeriments")
    req = _pares(entradas["Requeriments"]) if "Requeriments" in entradas else {}
    requerimientos = {o: req.get(o, 0) for o in solicitantes}
    return Instancia(
        canales=escalar("NumberChannels"),
        separacion=escalar("ChannelSeparation"),
        tope=escalar("MaxChannelAssignationByOperator"),
        presentes=lista("PresentOperators"),
        requerimientos=requerimientos,
        asignacion_actual=_matriz(entradas["ChannelAssignation"]) if "ChannelAssignation" in entradas else {},
        en_subdivisiones=lista("ChannelAssignInDivisions"),
        reservados=lista("ReservedChannels"),
        inutilizables=lista("DisabledChannels"),
        maximo_subdivisiones=_pares(entradas["MaxAssignationsSubDivision"])
        if "MaxAssignationsSubDivision" in entradas else {},
        tipo_lugar=escalar("GeograficAssignationType"),
        id_lugar=escalar("GeograficAssignationID"),
        banda=escalar("FrequencyBand"),
        rango=escalar("FrequencyRank"),
    )


def _i(padre, valor) -> Element:
    nodo = SubElement(padre, "i")
    nodo.text = str(int(valor))
    return nodo


def _entry(dic, llave: str) -> Element:
    return SubElement(dic, "entry", key=llave)


def escribir_entrada(inst: Instancia) -> bytes:
    raiz = Element("instance")
    presentacion = SubElement(raiz, "presentation", nbSolutions="?", format="XCSP 2.1")
    presentacion.text = "Representacion entrada de problema gestión espectro radioeléctrico"
    dic = SubElement(raiz, "dict")
    escalares = [
        ("GeograficAssignationType", inst.tipo_lugar),
        ("GeograficAssignationID", inst.id_lugar),
        ("FrequencyBand", inst.banda),
        ("FrequencyRank", inst.rango),
        ("NumberChannels", inst.canales),
        ("NumberPresentOperators", len(inst.presentes)),
        ("NumberOfOperatorWithRequirements", len(inst.requerimientos)),
        ("ChannelSeparation", inst.separacion),
    ]
    for llave, valor in escalares:
        _i(_entry(dic, llave), valor)
    for llave, valores in (("PresentOperators", inst.presentes), ("OperatorsWithRequeriments", inst.solicitantes)):
        lst = SubElement(_entry(dic, llave), "list")
        for v in valores:
            _i(lst, v)
    for llave, pares in (
        ("Requeriments", inst.requerimientos),
        ("MaxAssignationsSubDivision", {o: inst.maximo_subdivisiones.get(o, 0) for o in inst.solicitantes}),
    ):
        tupla = SubElement(_entry(dic, llave), "tuple")
        for o, v in pares.items():
            _i(SubElement(SubElement(tupla, "i"), "entry", key=str(o)), v)
    for llave, valores in (
        ("ChannelAssignInDivisions", inst.en_subdivisiones),
        ("ReservedChannels", inst.reservados),
        ("DisabledChannels", inst.inutilizables),
    ):
        lst = SubElement(_entry(dic, llave), "list")
        for v in valores:
            _i(lst, v)
    tupla = SubElement(_entry(dic, "ChannelAssignation"), "tuple")
    for o in inst.presentes:
        entry = SubElement(SubElement(tupla, "i"), "entry", key=str(o))
        lst = SubElement(SubElement(entry, "i"), "list")
        for v in inst.fila_actual(o):
            _i(lst, v)
    _i(_entry(dic, "MaxChannelAssignationByOperator"), inst.tope)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(raiz, encoding="unicode").encode()


def _texto(padre, etiqueta: str, valor) -> None:
    SubElement(padre, etiqueta).text = "" if valor is None else str(valor)


def escribir_salida(resultado: dict) -> bytes:
    """Salida con el formato de la seccion 5.2; las soluciones van de mejor a peor costo."""
    raiz = Element("solutions")
    cab = resultado.get("cabecera", {})
    head = SubElement(raiz, "head", solution="Optima" if resultado.get("optima") else "noOptima")
    for etiqueta in (
        "geograficAssignationType", "geograficAssignationID", "frequencyBand", "frequencyRank",
        "channelsNumber", "operatorsNumber", "channelSeparation", "numberOperatorPerChannel",
        "considerTop", "staticAssignation", "considerSeparation", "numSolutions",
        "spacesCreated", "spacesSucceeded", "FDVariables", "propagators", "memoryUsage", "executionTime",
    ):
        _texto(head, etiqueta, cab.get(etiqueta))
    soluciones = sorted(resultado.get("soluciones", []), key=lambda s: (s.get("violaciones", 0), s["costos"]["total"]))
    for n, sol in enumerate(soluciones):
        nodo = SubElement(raiz, "solution", id=str(n))
        costs = SubElement(nodo, "costs")
        if "violaciones" in sol:
            _texto(costs, "violations", sol["violaciones"])
        _texto(costs, "blocksNumber", sol["costos"]["bloques"])
        _texto(costs, "difChannelNumberMaxBlockFree", sol["costos"]["dif_bloque_libre"])
        _texto(costs, "channelNumberUseless", sol["costos"]["inutilizados"])
        _texto(costs, "totalCost", sol["costos"]["total"])
        report = SubElement(nodo, "report")
        for operador, fila in sol["asignacion"].items():
            op = SubElement(report, "operator", name=str(operador))
            canales = SubElement(op, "channels")
            for c, valor in enumerate(fila, start=1):
                SubElement(canales, "channel", ID=str(c)).text = str(valor)
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(raiz, encoding="unicode").encode()


def leer_salida(texto: str | bytes) -> dict:
    """Lee una salida del aplicativo (restricciones o genético)."""
    try:
        raiz = fromstring(texto)
    except Exception as exc:
        raise ErrorXML(f"XML mal formado: {exc}") from exc
    head = raiz.find("head")
    cabecera = {}
    if head is not None:
        cabecera = {h.tag: (h.text or "").strip() for h in head}
    soluciones = []
    for sol in raiz.findall("solution"):
        costs = sol.find("costs")

        def costo(etiqueta: str) -> int:
            return _entero(costs.find(etiqueta)) if costs is not None and costs.find(etiqueta) is not None else 0

        asignacion = {}
        for op in sol.findall("./report/operator"):
            asignacion[op.get("name")] = [int((ch.text or "0").strip()) for ch in op.findall("./channels/channel")]
        datos = {
            "costos": {
                "bloques": costo("blocksNumber"),
                "dif_bloque_libre": costo("difChannelNumberMaxBlockFree"),
                "inutilizados": costo("channelNumberUseless"),
                "total": costo("totalCost"),
            },
            "asignacion": asignacion,
        }
        if costs is not None and costs.find("violations") is not None:
            datos["violaciones"] = costo("violations")
        soluciones.append(datos)
    return {
        "optima": head is not None and head.get("solution") == "Optima",
        "cabecera": cabecera,
        "soluciones": soluciones,
    }
