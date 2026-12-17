from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import close_old_connections

from gestion.models import Ejecucion, EntradaXML
from gestion.servicios import ejemplos as ej
from gestion.servicios import genetico, solver


def _grupo(clave: str) -> str:
    return clave.rsplit("-it", 1)[0] if "-it" in clave else clave


class Command(BaseCommand):
    help = "Carga como ejemplos las instancias de solver/data resueltas con MiniZinc y una corrida del genético sobre entrada1."

    def add_arguments(self, parser):
        parser.add_argument("--tiempo-ms", type=int, default=20000, help="Límite por instancia (por defecto 20 s).")
        parser.add_argument("--solver", default="cp-sat", choices=solver.SOLVERS,
                            help="cp-sat por defecto: el Gecode 6.4 de la imagen no prueba el óptimo de E1 en 20 s.")
        parser.add_argument("--instancias", nargs="*", help="Claves a cargar (por defecto todas).")
        parser.add_argument("--directorio", type=Path, default=ej.DIRECTORIO_DATOS)
        parser.add_argument("--paralelo", type=int, default=3, help="Instancias que se resuelven a la vez.")
        parser.add_argument("--si-incompleto", action="store_true",
                            help="No hace nada si ya están todos los ejemplos (para el arranque del contenedor).")
        parser.add_argument("--rehacer", action="store_true", help="Borra los ejemplos y los vuelve a calcular.")

    def handle(self, *args, tiempo_ms, solver: str, instancias, directorio, paralelo, si_incompleto, rehacer, **o):
        elegidas = [e for e in ej.EJEMPLOS if not instancias or e["clave"] in instancias]
        if instancias and len(elegidas) != len(set(instancias) - {ej.GENETICO["clave"]}):
            raise CommandError("Alguna clave no existe: " + ", ".join(e["clave"] for e in ej.EJEMPLOS))
        con_genetico = not instancias or ej.GENETICO["clave"] in instancias
        if rehacer:
            Ejecucion.objects.filter(ejemplo=True).delete()
            EntradaXML.objects.filter(ejemplo=True).delete()
        hechas = set(Ejecucion.objects.filter(ejemplo=True).values_list("referencia_tesis__clave", flat=True))
        if si_incompleto and len(hechas) >= ej.TOTAL:
            self.stdout.write("Los ejemplos ya están cargados.")
            return
        pendientes = [e for e in elegidas if e["clave"] not in hechas]
        trabajos = []
        for e in pendientes:
            inst, opciones = ej.instancia_y_opciones(
                directorio / f"{e['clave']}.dzn", ej.LUGARES.get(e["clave"]), tiempo_ms=tiempo_ms)
            trabajos.append((e, inst, opciones))

        def resolver(trabajo):
            e, inst, opciones = trabajo
            try:
                return self._resolver(inst, opciones, solver)
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=max(1, paralelo)) as grupo:
            resultados = list(grupo.map(resolver, trabajos))
        entradas: dict[str, EntradaXML] = {}
        for (e, inst, opciones), (resultado, error) in zip(trabajos, resultados):
            entrada = self._entrada(entradas, e, inst)
            cota = ej.cota_banda_vacia(inst, opciones)
            if resultado and cota is not None and resultado["soluciones"]:
                if resultado["soluciones"][0]["costos"]["total"] > cota:
                    construida, motivo = ej.solucion_por_construccion(inst, opciones)
                    if construida:
                        resultado["soluciones"].insert(0, construida)
                        resultado["construccion"] = True
                        self.stdout.write(f"{e['clave']}: el solver no llegó a la cota {cota}; se agrega la construcción.")
                    else:
                        self.stdout.write(self.style.WARNING(f"{e['clave']}: construcción descartada, {motivo}."))
                if resultado["soluciones"][0]["costos"]["total"] == cota:
                    resultado["optima"] = True
                    resultado["optima_por_cota"] = cota
            Ejecucion.objects.create(
                usuario=None, entrada=entrada, nombre=e["nombre"], aplicativo=Ejecucion.RESTRICCIONES,
                iteracion=e.get("iteracion", 1), instancia=inst.a_dict(),
                parametros={**asdict(opciones), "solver": solver}, resultado=resultado, error=error,
                ejemplo=True, referencia_tesis=ej.referencia(e),
            )
            self.stdout.write(f"{e['clave']}: {self._resumen(resultado, error)}")
        if con_genetico and ej.GENETICO["clave"] not in hechas:
            self._genetico(directorio, entradas)
        self.stdout.write(self.style.SUCCESS(f"Ejemplos: {Ejecucion.objects.filter(ejemplo=True).count()} de {ej.TOTAL}."))

    @staticmethod
    def _resolver(inst, opciones, nombre):
        try:
            return solver.resolver(inst, opciones, solver=nombre), ""
        except (solver.ErrorSolver, ValueError) as exc:
            return None, str(exc)

    @staticmethod
    def _resumen(resultado, error):
        if error:
            return "error: " + error[:80]
        sols = resultado["soluciones"]
        return f"{resultado['estado']} {sols[0]['costos']['total']}" if sols else resultado["estado"]

    @staticmethod
    def _entrada(entradas, e, inst):
        grupo = _grupo(e["clave"])
        if grupo not in entradas:
            nombre = f"Ejemplo {grupo}"
            entradas[grupo], _ = EntradaXML.objects.get_or_create(
                ejemplo=True, nombre=nombre, defaults={"usuario": None, "datos": inst.a_dict()})
        return entradas[grupo]

    def _genetico(self, directorio, entradas):
        inst, _ = ej.instancia_y_opciones(directorio / "entrada1.dzn", ej.LUGARES["entrada1"])
        parametros = genetico.ParametrosGenetico(semilla=2012)
        try:
            resultado, error = genetico.ejecutar(inst, parametros), ""
        except (genetico.ErrorGenetico, ValueError) as exc:
            resultado, error = None, str(exc)
        Ejecucion.objects.create(
            usuario=None, entrada=self._entrada(entradas, {"clave": "entrada1"}, inst), nombre=ej.GENETICO["nombre"],
            aplicativo=Ejecucion.GENETICO, instancia=inst.a_dict(), parametros=asdict(parametros),
            resultado=resultado, error=error, ejemplo=True, referencia_tesis=ej.referencia(ej.GENETICO),
        )
        self.stdout.write(f"genetico-entrada1: {self._resumen(resultado, error) if resultado else error}")
