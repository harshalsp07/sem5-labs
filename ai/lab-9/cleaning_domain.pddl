(define (domain cleaning-domain)
  (:requirements :strips :typing :negative-preconditions)

  (:types
    robot location
  )

  (:predicates
    (at ?r - robot ?loc - location)
    (connected ?from - location ?to - location)
    (dirty ?loc - location)
    (swept ?loc - location)
    (mopped ?loc - location)
    (has-trash ?loc - location)
    (carrying-trash ?r - robot)
    (is-dustbin ?loc - location)
  )

  (:action move
    :parameters (?r - robot ?from - location ?to - location)
    :precondition (and (at ?r ?from) (connected ?from ?to))
    :effect (and (not (at ?r ?from)) (at ?r ?to))
  )

  (:action sweep
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (dirty ?loc))
    :effect (and (not (dirty ?loc)) (swept ?loc))
  )

  (:action mop
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (swept ?loc))
    :effect (mopped ?loc)
  )

  (:action pick-trash
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (has-trash ?loc) (not (carrying-trash ?r)))
    :effect (and (not (has-trash ?loc)) (carrying-trash ?r))
  )

  (:action drop-trash
    :parameters (?r - robot ?loc - location)
    :precondition (and (at ?r ?loc) (is-dustbin ?loc) (carrying-trash ?r))
    :effect (not (carrying-trash ?r))
  )
)
