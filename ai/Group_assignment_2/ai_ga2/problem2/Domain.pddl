(define (domain mars-rover)
  (:requirements :strips :typing)
  (:types
    location rock bay
  )
  (:predicates
    (at-rover ?l - location)
    (connected ?from - location ?to - location)
    (at-rock ?r - rock ?l - location)
    (in-bay ?r - rock ?b - bay)
    (empty ?b - bay)
    (at-drill ?l - location)
    (carrying-drill)
    (is-hard ?r - rock)
    (is-soft ?r - rock)
  )

  (:action move
    :parameters (?from - location ?to - location)
    :precondition (and (at-rover ?from) (connected ?from ?to))
    :effect (and (not (at-rover ?from)) (at-rover ?to))
  )

  (:action pick-drill
    :parameters (?l - location)
    :precondition (and (at-rover ?l) (at-drill ?l))
    :effect (and (not (at-drill ?l)) (carrying-drill))
  )

  (:action collect-soft
    :parameters (?r - rock ?b - bay ?l - location)
    :precondition (and (at-rover ?l) (at-rock ?r ?l) (is-soft ?r) (empty ?b))
    :effect (and (not (at-rock ?r ?l)) (not (empty ?b)) (in-bay ?r ?b))
  )

  (:action collect-hard
    :parameters (?r - rock ?b - bay ?l - location)
    :precondition (and (at-rover ?l) (at-rock ?r ?l) (is-hard ?r) (carrying-drill) (empty ?b))
    :effect (and (not (at-rock ?r ?l)) (not (empty ?b)) (in-bay ?r ?b))
  )

  (:action deposit
    :parameters (?r - rock ?b - bay ?l - location)
    :precondition (and (at-rover ?l) (in-bay ?r ?b))
    :effect (and (not (in-bay ?r ?b)) (empty ?b) (at-rock ?r ?l))
  )
)
