(define (problem cleaning-problem)
  (:domain cleaning-domain)

  (:objects
    robot1 - robot
    classroom cafeteria dustbin - location
  )

  (:init
    (at robot1 classroom)
    (connected classroom cafeteria)
    (connected cafeteria classroom)
    (connected cafeteria dustbin)
    (connected dustbin cafeteria)
    (dirty classroom)
    (dirty cafeteria)
    (has-trash classroom)
    (has-trash cafeteria)
    (is-dustbin dustbin)
  )

  (:goal
    (and
      (mopped classroom)
      (mopped cafeteria)
      (not (has-trash classroom))
      (not (has-trash cafeteria))
      (not (carrying-trash robot1))
    )
  )
)
