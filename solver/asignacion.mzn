% Modelo de asignacion de canales del trabajo de grado (2012), capitulo 4.
% Notacion del documento: C, OPp, OPi, OPt, Req, BI, CP, CI, CR, AP, Sep, Tope, R, CAC.
% El modelo no trae item solve: lo ponen satisfacer.mzn y optimizar.mzn.
% Todos los parametros vienen del .dzn; ver solver/data/.

int: C;
set of int: CANALES = 1..C;

% OPt en el orden OPi ++ (OPp \ OPi); los indices 1..nOp recorren OPt.
int: nOp;
set of int: OPT = 1..nOp;
array[OPT] of int: opId;
array[OPT] of bool: enOPi;
array[OPT] of bool: enOPp;
array[OPT] of int: Req;
array[OPT] of int: AP;
array[OPT, CANALES] of 0..1: BI;

array[CANALES] of 0..1: CP;
array[CANALES] of 0..1: CI;
array[CANALES] of 0..1: CR;

int: SepEntrada;
int: TopeEntrada;
int: R;

% Debilidad y flexibilidad de restricciones (una iteracion).
bool: noSeparacion;
bool: noTope;
bool: noMantener;

int: peso1;
int: peso2;
int: peso3;

% 1 ninguno; 2 min CostT; 3 min Cost2; 4 min Cost1; 5 min Cost3.
int: motor;
int: estrategia;

int: Sep = if noSeparacion \/ R > 1 then 0 else SepEntrada endif;
int: Tope = if noTope then C else TopeEntrada endif;
bool: CAC = not noMantener;

constraint assert(motor in 1..5, "motor fuera de 1..5");
constraint assert(estrategia in 1..13, "estrategia fuera de 1..13");
constraint assert(R >= 1, "R debe ser al menos 1");

array[OPT, CANALES] of var 0..1: BO;

% (4.1) Con CAC, los operadores presentes que solicitan conservan sus canales.
constraint CAC -> forall(o in OPT where enOPi[o] /\ enOPp[o], c in CANALES where BI[o, c] = 1)(BO[o, c] = 1);

% (4.2) Los operadores presentes que no solicitan conservan su asignacion.
constraint forall(o in OPT where enOPp[o] /\ not enOPi[o], c in CANALES)(BO[o, c] = BI[o, c]);

% (4.3) Maximo R operadores por canal.
constraint forall(c in CANALES)(sum(o in OPT)(BO[o, c]) + CP[c] <= R);

% Implicita de (4.2), (4.3), (4.5) y (4.6): la demanda total cabe en la capacidad libre de la banda.
int: demanda = sum(o in OPT)(
  if enOPi[o] then Req[o] + if enOPp[o] then sum(c in CANALES)(BI[o, c]) else 0 endif
  else sum(c in CANALES)(BI[o, c]) endif);
constraint demanda <= sum(c in CANALES)(R - CP[c]);

% Implicita de (4.5), (4.6) y (4.8): lo que recibe cada solicitante cabe bajo el tope.
constraint forall(o in OPT where enOPi[o])(
  Req[o] + (if enOPp[o] then sum(c in CANALES)(BI[o, c]) else 0 endif) + AP[o] <= Tope
);

% (4.4) Canales reservados o inutilizables no se asignan a quien solicita.
constraint forall(c in CANALES where CI[c] + CR[c] >= 1)(sum(o in OPT where enOPi[o])(BO[o, c]) = 0);

% (4.5) y (4.6) Asignacion exacta a operadores nuevos y presentes que solicitan.
constraint forall(o in OPT where enOPi[o])(
  sum(c in CANALES)(BO[o, c]) = Req[o] + if enOPp[o] then sum(c in CANALES)(BI[o, c]) else 0 endif
);

% (4.7) Separacion minima entre operadores distintos (Sep = 0 cuando R > 1).
constraint forall(o in OPT where enOPi[o], p in OPT where p != o, s in 1..Sep, c in CANALES)(
  (c - s >= 1 -> BO[o, c] + BO[p, c - s] <= 1) /\ (c + s <= C -> BO[o, c] + BO[p, c + s] <= 1)
);

% (4.8) Tope legal por operador.
constraint forall(o in OPT where enOPi[o])(sum(c in CANALES)(BO[o, c]) + AP[o] <= Tope);

% Variables auxiliares del capitulo 4.
array[CANALES] of var bool: EC = [sum(o in OPT)(BO[o, c]) + CP[c] < 1 | c in CANALES];

array[OPT, CANALES] of var 0..1: CAO = array2d(OPT, CANALES, [
  if c < C then bool2int(BO[o, c] != BO[o, c + 1]) else BO[o, C] endif
  | o in OPT, c in CANALES]);

array[CANALES] of var 0..C: CLM;
constraint CLM[1] = bool2int(EC[1]);
constraint forall(c in 2..C)(CLM[c] = if EC[c] then CLM[c - 1] + 1 else 0 endif);

array[CANALES] of var bool: CAI = [
  Sep > 0 /\ exists(o in OPT)(
    exists(j in max(1, c - Sep)..c - 1)(BO[o, j] = 1 /\ BO[o, j + 1] = 0)
    \/ exists(j in c + 1..min(C, c + Sep))(BO[o, j] = 1 /\ BO[o, j - 1] = 0)
  )
  | c in CANALES];

% (4.9) a (4.12)
var 0..nOp * C: cost1 = (sum(o in OPT where enOPi[o], c in CANALES)(CAO[o, c]) + 1) div 2;
var 0..C: cost2 = C - max(CLM);
var 0..C: cost3 = sum(c in CANALES)(bool2int(CAI[c]));
var int: costT = peso1 * cost1 + peso2 * cost2 + peso3 * cost3;

var int: objetivo =
  if motor = 3 then cost2
  elseif motor = 4 then cost1
  elseif motor = 5 then cost3
  else costT endif;

% Estrategias de distribucion (tabla 6.1).
% ReqA: solicitantes con asignacion actual; NReqA: solicitantes sin asignacion.
array[int] of int: Reqs = [o | o in OPT where enOPi[o]];
array[int] of int: ReqA = [o | o in Reqs where enOPp[o]];
array[int] of int: NReqA = [o | o in Reqs where not enOPp[o]];
array[int] of int: ordenOperadores =
  if estrategia in 3..4 then ReqA ++ NReqA
  elseif estrategia in 5..6 then NReqA ++ ReqA
  elseif estrategia in 7..8 then sort_by(Reqs, [-Req[o] | o in Reqs])
  elseif estrategia in 9..10 then sort_by(Reqs, [Req[o] | o in Reqs])
  else Reqs endif;
array[int] of int: ordenCanales =
  if estrategia in {2, 4, 6, 8, 10} then reverse([c | c in CANALES]) else [c | c in CANALES] endif;
array[int] of var int: porRequerimiento = [BO[o, c] | o in ordenOperadores, c in ordenCanales];
array[int] of var int: todas = [BO[o, c] | o in OPT, c in CANALES];

ann: busqueda =
  if estrategia = 11 then int_search(todas, input_order, indomain_min)
  elseif estrategia = 12 then int_search(todas, first_fail, indomain_min)
  elseif estrategia = 13 then int_search(todas, input_order, indomain_reverse_split)
  else int_search(porRequerimiento, input_order, indomain_max) endif;

output [
  "costT=\(costT) cost1=\(cost1) cost2=\(cost2) cost3=\(cost3)\n"
] ++ [
  "operador \(opId[o]): " ++ concat([show(BO[o, c]) | c in CANALES]) ++ "\n" | o in OPT
];
