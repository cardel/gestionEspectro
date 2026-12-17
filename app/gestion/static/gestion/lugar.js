(function () {
  document.querySelectorAll("select[name$='tipo_lugar']").forEach(function (tipo) {
    const prefijo = tipo.name.slice(0, -"tipo_lugar".length);
    const campos = { 1: "division", 2: "departamento", 3: "municipio" };
    function actualizar() {
      Object.entries(campos).forEach(function ([valor, nombre]) {
        const campo = document.querySelector("[name='" + prefijo + nombre + "']");
        if (campo) { campo.closest(".campo").classList.toggle("lugar-oculto", tipo.value !== valor); }
      });
    }
    tipo.addEventListener("change", actualizar);
    actualizar();
  });
  const total = document.getElementById("id_iteraciones");
  if (total) {
    const filas = document.querySelectorAll("tr[data-iteracion]");
    const mostrar = function () {
      filas.forEach(function (fila) { fila.classList.toggle("d-none", Number(fila.dataset.iteracion) > Number(total.value)); });
    };
    total.addEventListener("input", mostrar);
    mostrar();
  }
})();
