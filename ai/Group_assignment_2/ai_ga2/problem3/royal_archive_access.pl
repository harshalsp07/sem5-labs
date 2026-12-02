% Step 1: Predicate logic representation
% Constants: mira, scroll_7
% Variables: X, Y
% Predicates: archivist(X), record(Y), verifies(X,Y), trusted(X), sealed(Y),
%             has_access(X,Y), permitted_to_inspect(X,Y), inspects(X,Y),
%             finds_mark(X,Y), stored_in_archive(Y)
%
% R1: forall X,Y (archivist(X) & record(Y) & verifies(X,Y) -> trusted(X))
% R2: forall X,Y (trusted(X) & sealed(Y) & has_access(X,Y) -> permitted_to_inspect(X,Y))
% R3: forall X,Y (record(Y) & inspects(X,Y) & finds_mark(X,Y) -> verifies(X,Y))
% R4: forall Y   (record(Y) & stored_in_archive(Y) -> sealed(Y))
% F5: record(scroll_7), stored_in_archive(scroll_7)
% F6: has_access(mira, scroll_7)
% F7: inspects(mira, scroll_7), finds_mark(mira, scroll_7)
% F8: archivist(mira)
% Goal: trusted(mira)

% Step 2: Negation of goal
% ~trusted(mira)

% Step 3: Implication removal (P -> Q becomes ~P | Q)
% R1: ~(archivist(X) & record(Y) & verifies(X,Y)) | trusted(X)
% R2: ~(trusted(X) & sealed(Y) & has_access(X,Y)) | permitted_to_inspect(X,Y)
% R3: ~(record(Y) & inspects(X,Y) & finds_mark(X,Y)) | verifies(X,Y)
% R4: ~(record(Y) & stored_in_archive(Y)) | sealed(Y)

% Step 4: Negation movement (De Morgan)
% R1: ~archivist(X) | ~record(Y) | ~verifies(X,Y) | trusted(X)
% R2: ~trusted(X) | ~sealed(Y) | ~has_access(X,Y) | permitted_to_inspect(X,Y)
% R3: ~record(Y) | ~inspects(X,Y) | ~finds_mark(X,Y) | verifies(X,Y)
% R4: ~record(Y) | ~stored_in_archive(Y) | sealed(Y)

% Step 5: Standardization (separate variables for each clause)
% R1: X1,Y1   R2: X2,Y2   R3: X3,Y3   R4: Y4

% Step 6: Skolemization
% There are no existential quantifiers, so no Skolem constants or functions are needed.

% Step 7: CNF clauses
cl(c1, [neg(archivist(X1)), neg(record(Y1)), neg(verifies(X1, Y1)), pos(trusted(X1))]).
cl(c2, [neg(trusted(X2)), neg(sealed(Y2)), neg(has_access(X2, Y2)), pos(permitted_to_inspect(X2, Y2))]).
cl(c3, [neg(record(Y3)), neg(inspects(X3, Y3)), neg(finds_mark(X3, Y3)), pos(verifies(X3, Y3))]).
cl(c4, [neg(record(Y4)), neg(stored_in_archive(Y4)), pos(sealed(Y4))]).
cl(c5a, [pos(record(scroll_7))]).
cl(c5b, [pos(stored_in_archive(scroll_7))]).
cl(c6, [pos(has_access(mira, scroll_7))]).
cl(c7a, [pos(inspects(mira, scroll_7))]).
cl(c7b, [pos(finds_mark(mira, scroll_7))]).
cl(c8, [pos(archivist(mira))]).
cl(c9, [neg(trusted(mira))]).

% Step 8: Resolution implementation and execution
resolve(C1, C2, R) :-
    select(L1, C1, Rest1),
    complement(L1, L2),
    select(L2, C2, Rest2),
    append(Rest1, Rest2, R0),
    sort(R0, R).

complement(pos(P), neg(P)).
complement(neg(P), pos(P)).

prove :-
    cl(c9, G),
    cl(c1, C1), resolve(G, C1, R1),
    format("1: resolve c9 with c1 -> ~w~n", [R1]),
    cl(c8, C8), resolve(R1, C8, R2),
    format("2: resolve with c8 -> ~w~n", [R2]),
    cl(c3, C3), resolve(R2, C3, R3),
    format("3: resolve with c3 -> ~w~n", [R3]),
    cl(c5a, C5), resolve(R3, C5, R4),
    format("4: resolve with c5a -> ~w~n", [R4]),
    cl(c7a, C7a), resolve(R4, C7a, R5),
    format("5: resolve with c7a -> ~w~n", [R5]),
    cl(c7b, C7b), resolve(R5, C7b, R6),
    format("6: resolve with c7b -> ~w~n", [R6]),
    R6 == [],
    writeln('Empty clause [] derived, so trusted(mira) is proved.').

:- initialization((prove -> true ; writeln('proof failed')), main).

