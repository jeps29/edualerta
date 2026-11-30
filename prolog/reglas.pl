% =====================================================================
% EduAlerta - Base de conocimiento (PARADIGMA LÓGICO - SWI-Prolog)
% Requerimientos: RF06 (clasificar riesgo), RF07 (explicar diagnóstico),
% RF08 (recomendar acción) y RF11 (umbrales configurables como hechos).
%
% Los HECHOS llegan por la entrada estándar desde Python, por ejemplo:
%   umbral(asistencia, 70).
%   promedio('U2023101', 'LP', 10.0).
% Las REGLAS de abajo deciden el riesgo a partir de esos hechos.
% =====================================================================
:- encoding(utf8).
:- dynamic umbral/2, promedio/3, asistencia/3, entregas/3, tendencia/3.

% --- Causas de riesgo: una regla por cada condición -------------------
causa(E, C, nota_baja) :-
    promedio(E, C, P), umbral(nota, U), P < U.
causa(E, C, inasistencia) :-
    asistencia(E, C, A), umbral(asistencia, U), A < U.
causa(E, C, entregas_incompletas) :-
    entregas(E, C, T), umbral(entregas, U), T < U.
causa(E, C, tendencia_negativa) :-
    tendencia(E, C, D), umbral(caida, U), D =< -U.

% RF07: todas las causas que se cumplen (backtracking + findall)
causas(E, C, Cs) :- findall(X, causa(E, C, X), Cs).

% --- RF06: nivel de riesgo ---------------------------------------------
riesgo(E, C, alto) :- causa(E, C, nota_baja), causa(E, C, inasistencia), !.
riesgo(E, C, alto) :- causas(E, C, Cs), length(Cs, N), N >= 3, !.
riesgo(E, C, medio) :- causa(E, C, _), !.
riesgo(_, _, bajo).

% --- RF08: acción recomendada para cada causa --------------------------
accion(nota_baja,            'Derivar a asesoría del curso').
accion(inasistencia,         'Citar a entrevista con el tutor').
accion(entregas_incompletas, 'Acordar un plan de entregas con el docente').
accion(tendencia_negativa,   'Hacer seguimiento semanal de sus notas').

acciones(E, C, As) :-
    causas(E, C, Cs),
    findall(A, (member(X, Cs), accion(X, A)), As).

% Diagnóstico completo: nivel + causas + acciones
explicar(E, C, Nivel, Causas, Acciones) :-
    riesgo(E, C, Nivel), causas(E, C, Causas), acciones(E, C, Acciones).

% --- Lectura de hechos desde la entrada estándar -----------------------
cargar_hechos :-
    read_term(user_input, T, []),
    (   T == end_of_file -> true
    ;   assertz(T), cargar_hechos ).

% --- Programa principal: una línea por estudiante y curso -------------
% Salida: codigo|curso|nivel|causa1,causa2|accion1;accion2
main :-
    set_stream(user_input, encoding(utf8)),
    set_stream(user_output, encoding(utf8)),
    cargar_hechos,
    forall(promedio(E, C, _),
           ( explicar(E, C, N, Cs, As),
             atomic_list_concat(Cs, ',', SC),
             atomic_list_concat(As, ';', SA),
             format("~w|~w|~w|~w|~w~n", [E, C, N, SC, SA]) )).

% Consulta de ejemplo en el intérprete (después de cargar hechos):
% ?- explicar('U2023101', 'LP', N, Causas, Acciones).
