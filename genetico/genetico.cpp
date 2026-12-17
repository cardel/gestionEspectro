// Algoritmo genetico para la asignacion de canales (capitulo 7 del trabajo de grado, 2012).
// Individuo: cadena de C*T bits, T = card(OPt), un bloque de C bits por operador.
// Aptitud (7.1): CostGenT = 10000 * T * C * NRe + CostT.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <random>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct Entrada {
    int C = 0;
    std::vector<int> opp, opi, req, opt, oppNoOpi, oppOpi, opiNoOpp;
    std::string asignacionesActuales, enSubdivisiones, reservados, inutilizados;
    int banda = 0, rango = 0, sep = 0, tope = 0, tipoLugar = 0, idLugar = 0;
};

struct Parametros {
    std::string entrada, salida;
    double tiempoMs = 2000;
    int soluciones = 1;
    int pesoBloques = 33, pesoBloqueLibre = 34, pesoInutilizados = 33;
    int ejecuciones = 1, poblacion = 30;
    double cruce = 0.9, mutacion = 0.02;
    unsigned semilla = 0;
    bool semillaFija = false;
};

struct Costos {
    int bloques = 0, difBloqueLibre = 0, inutilizados = 0, total = 0;
};

struct Evaluado {
    std::string individuo;
    int violaciones = 0;
    Costos costos;
    long long aptitud = 0;
};

class Lector {
public:
    explicit Lector(std::istream& in) : in_(in) {}
    int entero() {
        int v;
        if (!(in_ >> v)) throw std::runtime_error("entrada incompleta: se esperaba un entero");
        return v;
    }
    std::string palabra() {
        std::string s;
        if (!(in_ >> s)) throw std::runtime_error("entrada incompleta: se esperaba una cadena");
        return s;
    }
    std::vector<int> lista(int n, bool rellenoSiVacia) {
        std::vector<int> v;
        for (int i = 0; i < n; ++i) v.push_back(entero());
        if (n == 0 && rellenoSiVacia) entero();
        return v;
    }
private:
    std::istream& in_;
};

std::string bits(Lector& lector, std::size_t longitud, const char* nombre) {
    std::string s = lector.palabra();
    if (longitud == 0) return "";
    if (s.size() != longitud || s.find_first_not_of("01") != std::string::npos)
        throw std::runtime_error(std::string("cadena de bits invalida: ") + nombre);
    return s;
}

Entrada leerEntrada(const std::string& ruta) {
    std::ifstream archivo(ruta);
    if (!archivo) throw std::runtime_error("no se puede abrir la entrada " + ruta);
    Lector l(archivo);
    Entrada e;
    e.C = l.entero();
    int P = l.entero(), T = l.entero(), N = l.entero(), NnI = l.entero(), NI = l.entero(), InN = l.entero();
    if (e.C <= 0 || P < 0 || T < 0 || N <= 0 || NnI < 0 || NI < 0 || InN < 0)
        throw std::runtime_error("tamanos invalidos en la entrada");
    e.opp = l.lista(P, true);
    e.opi = l.lista(T, false);
    e.req = l.lista(T, false);
    e.opt = l.lista(N, false);
    e.oppNoOpi = l.lista(NnI, true);
    e.oppOpi = l.lista(NI, true);
    e.opiNoOpp = l.lista(InN, true);
    if (P == 0) l.palabra();
    else e.asignacionesActuales = bits(l, static_cast<std::size_t>(e.C) * P, "asignaciones actuales");
    e.enSubdivisiones = bits(l, e.C, "subdivisiones");
    e.reservados = bits(l, e.C, "reservados");
    e.inutilizados = bits(l, e.C, "inutilizados");
    e.banda = l.entero();
    e.rango = l.entero();
    e.sep = l.entero();
    e.tope = l.entero();
    e.tipoLugar = l.entero();
    e.idLugar = l.entero();
    return e;
}

class Problema {
public:
    Problema(const Entrada& e, const Parametros& p) : e_(e), p_(p), C_(e.C), T_(static_cast<int>(e.opt.size())) {
        for (std::size_t k = 0; k < e.opp.size(); ++k) indicePresente_[e.opp[k]] = static_cast<int>(k);
        for (std::size_t k = 0; k < e.opi.size(); ++k) requerimiento_[e.opi[k]] = e.req[k];
    }

    int longitud() const { return C_ * T_; }

    bool solicita(int i) const { return requerimiento_.count(e_.opt[i]) > 0; }

    int actual(int i, int c) const {
        auto it = indicePresente_.find(e_.opt[i]);
        if (it == indicePresente_.end()) return 0;
        return e_.asignacionesActuales[it->second * C_ + c] == '1';
    }

    bool presente(int i) const { return indicePresente_.count(e_.opt[i]) > 0; }

    int bit(const std::string& s, int i, int c) const { return s[i * C_ + c] == '1'; }

    Costos costos(const std::string& s) const {
        Costos k;
        int cambios = 0;
        for (int i = 0; i < T_; ++i) {
            if (!solicita(i)) continue;
            for (int c = 0; c < C_ - 1; ++c) cambios += bit(s, i, c) != bit(s, i, c + 1);
            cambios += bit(s, i, C_ - 1);
        }
        k.bloques = (cambios + 1) / 2;

        int mayor = 0, racha = 0;
        for (int c = 0; c < C_; ++c) {
            int ocupado = e_.enSubdivisiones[c] == '1';
            for (int i = 0; i < T_; ++i) ocupado += bit(s, i, c);
            racha = ocupado < 1 ? racha + 1 : 0;
            mayor = std::max(mayor, racha);
        }
        k.difBloqueLibre = C_ - mayor;

        std::set<int> marcados;
        for (int i = 0; i < T_ && e_.sep > 0; ++i) {
            for (int c = 0; c < C_ - 1; ++c) {
                if (bit(s, i, c) == 1 && bit(s, i, c + 1) == 0)
                    for (int d = 1; d <= e_.sep && c + d < C_; ++d) marcados.insert(c + d);
                if (bit(s, i, c) == 0 && bit(s, i, c + 1) == 1)
                    for (int d = 0; d < e_.sep && c - d >= 0; ++d) marcados.insert(c - d);
            }
        }
        k.inutilizados = static_cast<int>(marcados.size());
        k.total = p_.pesoBloques * k.bloques + p_.pesoBloqueLibre * k.difBloqueLibre + p_.pesoInutilizados * k.inutilizados;
        return k;
    }

    int violaciones(const std::string& s) const {
        int nre = 0;
        for (int c = 0; c < C_; ++c) {
            int usados = e_.enSubdivisiones[c] == '1';
            int deSolicitantes = 0;
            for (int i = 0; i < T_; ++i) {
                usados += bit(s, i, c);
                if (solicita(i)) deSolicitantes += bit(s, i, c);
            }
            if (usados > 1) nre += usados - 1;
            if ((e_.reservados[c] == '1' || e_.inutilizados[c] == '1') && deSolicitantes > 0) nre += deSolicitantes;
        }
        for (int i = 0; i < T_; ++i) {
            int asignados = 0, previos = 0;
            for (int c = 0; c < C_; ++c) {
                int a = bit(s, i, c), b = actual(i, c);
                asignados += a;
                previos += b;
                if (presente(i) && !solicita(i) && a != b) ++nre;
                if (presente(i) && solicita(i) && b == 1 && a == 0) ++nre;
            }
            if (solicita(i)) {
                int esperado = requerimiento_.at(e_.opt[i]) + (presente(i) ? previos : 0);
                nre += std::abs(asignados - esperado);
                if (asignados > e_.tope) ++nre;
                for (int j = 0; j < T_; ++j) {
                    if (j == i) continue;
                    for (int c = 0; c < C_; ++c) {
                        if (!bit(s, i, c)) continue;
                        for (int d = 1; d <= e_.sep; ++d) {
                            if (c - d >= 0 && bit(s, j, c - d)) ++nre;
                            if (c + d < C_ && bit(s, j, c + d)) ++nre;
                        }
                    }
                }
            }
        }
        return nre;
    }

    Evaluado evaluar(const std::string& s) const {
        Evaluado ev;
        ev.individuo = s;
        ev.violaciones = violaciones(s);
        ev.costos = costos(s);
        ev.aptitud = 10000LL * T_ * C_ * ev.violaciones + ev.costos.total;
        return ev;
    }

private:
    const Entrada& e_;
    const Parametros& p_;
    int C_, T_;
    std::map<int, int> indicePresente_;
    std::map<int, int> requerimiento_;
};

bool mejor(const Evaluado& a, const Evaluado& b) { return a.aptitud < b.aptitud; }

// Sigma truncation con 1.5 desviaciones sobre la aptitud normalizada.
std::vector<Evaluado> truncar(const std::vector<Evaluado>& ordenada) {
    double maximo = static_cast<double>(std::max<long long>(1, ordenada.back().aptitud));
    double media = 0;
    for (const auto& ev : ordenada) media += ev.aptitud / maximo;
    media /= ordenada.size();
    double varianza = 0;
    for (const auto& ev : ordenada) varianza += std::pow(ev.aptitud / maximo - media, 2);
    varianza /= std::max<std::size_t>(1, ordenada.size() - 1);
    double corte = media + 1.5 * std::sqrt(varianza);
    std::vector<Evaluado> quedan;
    for (const auto& ev : ordenada)
        if (ev.aptitud / maximo <= corte) quedan.push_back(ev);
    if (quedan.empty()) quedan.push_back(ordenada.front());
    return quedan;
}

// Ruleta con P punteros r_j = (r + j - 1) / P sobre pesos que favorecen la menor aptitud.
std::vector<std::string> ruleta(const std::vector<Evaluado>& candidatos, int P, std::mt19937& gen) {
    long long peor = 0;
    for (const auto& ev : candidatos) peor = std::max(peor, ev.aptitud);
    std::vector<double> acumulado;
    double total = 0;
    for (const auto& ev : candidatos) {
        total += static_cast<double>(peor - ev.aptitud) + 1.0;
        acumulado.push_back(total);
    }
    std::uniform_real_distribution<double> u(0.0, 1.0);
    double r = u(gen);
    std::vector<std::string> elegidos;
    std::size_t k = 0;
    for (int j = 1; j <= P; ++j) {
        double puntero = (r + j - 1) / P * total;
        while (k + 1 < acumulado.size() && acumulado[k] < puntero) ++k;
        elegidos.push_back(candidatos[k].individuo);
    }
    std::shuffle(elegidos.begin(), elegidos.end(), gen);
    return elegidos;
}

std::vector<Evaluado> ejecutar(const Problema& problema, const Parametros& p, std::mt19937& gen) {
    const int L = problema.longitud();
    std::uniform_int_distribution<int> moneda(0, 1);
    std::uniform_real_distribution<double> u(0.0, 1.0);
    std::uniform_int_distribution<int> posicion(0, L - 1);

    std::vector<Evaluado> poblacion;
    for (int i = 0; i < p.poblacion; ++i) {
        std::string s(L, '0');
        for (auto& b : s) b = moneda(gen) ? '1' : '0';
        poblacion.push_back(problema.evaluar(s));
    }
    const auto inicio = std::chrono::steady_clock::now();
    auto transcurrido = [&] {
        return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - inicio).count();
    };
    do {
        std::sort(poblacion.begin(), poblacion.end(), mejor);
        auto seleccion = ruleta(truncar(poblacion), p.poblacion, gen);
        std::vector<Evaluado> hijos;
        for (std::size_t i = 0; i + 1 < seleccion.size() && static_cast<int>(hijos.size()) < p.poblacion; i += 2) {
            if (u(gen) > p.cruce || L < 2) continue;
            int punto = 1 + static_cast<int>(u(gen) * (L - 1));
            punto = std::min(punto, L - 1);
            std::string a = seleccion[i].substr(0, punto) + seleccion[i + 1].substr(punto);
            std::string b = seleccion[i + 1].substr(0, punto) + seleccion[i].substr(punto);
            for (std::string* h : {&a, &b}) {
                if (u(gen) <= p.mutacion) {
                    int k = posicion(gen);
                    (*h)[k] = (*h)[k] == '1' ? '0' : '1';
                }
                if (static_cast<int>(hijos.size()) < p.poblacion) hijos.push_back(problema.evaluar(*h));
            }
        }
        std::vector<Evaluado> siguiente = hijos;
        for (std::size_t i = 0; static_cast<int>(siguiente.size()) < p.poblacion && i < poblacion.size(); ++i)
            siguiente.push_back(poblacion[i]);
        poblacion.swap(siguiente);
    } while (transcurrido() < p.tiempoMs);
    std::sort(poblacion.begin(), poblacion.end(), mejor);
    return poblacion;
}

void escribirSalida(const Entrada& e, const Parametros& p, const std::vector<Evaluado>& finales, double segundos) {
    std::ofstream out(p.salida);
    if (!out) throw std::runtime_error("no se puede escribir la salida " + p.salida);
    const int n = std::min<int>(p.soluciones, static_cast<int>(finales.size()));
    out << "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<solutions>\n\t<head solution=\"noOptima\">\n";
    out << "\t\t<geograficAssignationType>" << e.tipoLugar << "</geograficAssignationType>\n";
    out << "\t\t<geograficAssignationID>" << e.idLugar << "</geograficAssignationID>\n";
    out << "\t\t<frequencyBand>" << e.banda << "</frequencyBand>\n";
    out << "\t\t<frequencyRank>" << e.rango << "</frequencyRank>\n";
    out << "\t\t<channelsNumber>" << e.C << "</channelsNumber>\n";
    out << "\t\t<operatorsNumber>" << e.opt.size() << "</operatorsNumber>\n";
    out << "\t\t<channelSeparation>" << e.sep << "</channelSeparation>\n";
    out << "\t\t<numberOperatorPerChannel>1</numberOperatorPerChannel>\n";
    out << "\t\t<numSolutions>" << n << "</numSolutions>\n";
    out << "\t\t<executionTime>" << segundos << "</executionTime>\n\t</head>\n";
    for (int s = 0; s < n; ++s) {
        const auto& ev = finales[s];
        out << "\t<solution id=\"" << s << "\">\n\t\t<costs>\n";
        out << "\t\t\t<violations>" << ev.violaciones << "</violations>\n";
        out << "\t\t\t<blocksNumber>" << ev.costos.bloques << "</blocksNumber>\n";
        out << "\t\t\t<difChannelNumberMaxBlockFree>" << ev.costos.difBloqueLibre << "</difChannelNumberMaxBlockFree>\n";
        out << "\t\t\t<channelNumberUseless>" << ev.costos.inutilizados << "</channelNumberUseless>\n";
        out << "\t\t\t<totalCost>" << ev.costos.total << "</totalCost>\n\t\t</costs>\n\t\t<report>\n";
        for (std::size_t i = 0; i < e.opt.size(); ++i) {
            out << "\t\t\t<operator name=\"" << e.opt[i] << "\">\n\t\t\t\t<channels>\n";
            for (int c = 0; c < e.C; ++c)
                out << "\t\t\t\t\t<channel ID=\"" << c + 1 << "\">" << ev.individuo[i * e.C + c] << "</channel>\n";
            out << "\t\t\t\t</channels>\n\t\t\t</operator>\n";
        }
        out << "\t\t</report>\n\t</solution>\n";
    }
    out << "</solutions>\n";
}

int entero(const std::string& valor, const std::string& nombre) {
    try {
        std::size_t usado = 0;
        int v = std::stoi(valor, &usado);
        if (usado != valor.size()) throw std::invalid_argument(nombre);
        return v;
    } catch (const std::exception&) {
        throw std::runtime_error("valor invalido para " + nombre + ": " + valor);
    }
}

Parametros leerParametros(int argc, char* argv[]) {
    Parametros p;
    std::vector<std::pair<std::string, std::string>> pares;
    for (int i = 1; i < argc; ++i) {
        std::string a = argv[i];
        auto igual = a.find('=');
        if (a.rfind("--", 0) == 0 && igual != std::string::npos) {
            pares.emplace_back(a.substr(2, igual - 2), a.substr(igual + 1));
        } else if (a.rfind("-", 0) == 0 && i + 1 < argc) {
            pares.emplace_back(a.substr(a.rfind("--", 0) == 0 ? 2 : 1), argv[++i]);
        } else {
            throw std::runtime_error("argumento no reconocido: " + a);
        }
    }
    for (const auto& [clave, valor] : pares) {
        if (clave == "file" || clave == "f" || clave == "i") p.entrada = valor;
        else if (clave == "o") p.salida = valor;
        else if (clave == "tm") p.tiempoMs = entero(valor, clave);
        else if (clave == "t") p.tiempoMs = 1000.0 * entero(valor, clave);
        else if (clave == "ns" || clave == "s") p.soluciones = entero(valor, clave);
        else if (clave == "pnb" || clave == "pb") p.pesoBloques = entero(valor, clave);
        else if (clave == "psm" || clave == "pd") p.pesoBloqueLibre = entero(valor, clave);
        else if (clave == "pnc" || clave == "pn") p.pesoInutilizados = entero(valor, clave);
        else if (clave == "n") p.ejecuciones = entero(valor, clave);
        else if (clave == "p") p.poblacion = entero(valor, clave);
        else if (clave == "ec") p.cruce = entero(valor, clave) / 100.0;
        else if (clave == "em") p.mutacion = entero(valor, clave) / 100.0;
        else if (clave == "seed") { p.semilla = static_cast<unsigned>(entero(valor, clave)); p.semillaFija = true; }
        else throw std::runtime_error("parametro desconocido: " + clave);
    }
    if (p.entrada.empty() || p.salida.empty()) throw std::runtime_error("faltan --file y --o");
    if (p.poblacion < 2 || p.ejecuciones < 1 || p.soluciones < 1 || p.tiempoMs < 0)
        throw std::runtime_error("poblacion >= 2, ejecuciones >= 1, soluciones >= 1 y tiempo >= 0");
    if (p.cruce < 0 || p.cruce > 1 || p.mutacion < 0 || p.mutacion > 1)
        throw std::runtime_error("las probabilidades van de 0 a 100");
    return p;
}

}  // namespace

int main(int argc, char* argv[]) {
    try {
        Parametros p = leerParametros(argc, argv);
        Entrada e = leerEntrada(p.entrada);
        Problema problema(e, p);
        std::mt19937 gen(p.semillaFija ? p.semilla : std::random_device{}());
        const auto inicio = std::chrono::steady_clock::now();
        std::vector<Evaluado> finales;
        for (int k = 0; k < p.ejecuciones; ++k) {
            auto poblacion = ejecutar(problema, p, gen);
            finales.insert(finales.end(), poblacion.begin(), poblacion.end());
        }
        std::stable_sort(finales.begin(), finales.end(), mejor);
        double segundos = std::chrono::duration<double>(std::chrono::steady_clock::now() - inicio).count();
        escribirSalida(e, p, finales, segundos);
    } catch (const std::exception& ex) {
        std::cerr << "genetico: " << ex.what() << "\n";
        return 2;
    }
    return 0;
}
