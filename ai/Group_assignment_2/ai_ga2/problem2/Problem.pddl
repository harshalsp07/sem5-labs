(define (problem mars-rover-p1)
  (:domain mars-rover)
  (:objects
    Base SiteA SiteB SiteC SiteD SiteE SiteF - location
    Rock1 Rock2 Rock3 Rock4 Rock5 - rock
    Bay1 Bay2 - bay
  )
  (:init
    (at-rover Base)
    (at-drill SiteE)
    (empty Bay1)
    (empty Bay2)

    (is-soft Rock1)
    (is-soft Rock2)
    (is-hard Rock3)
    (is-soft Rock4)
    (is-hard Rock5)

    (at-rock Rock1 SiteA)
    (at-rock Rock2 SiteB)
    (at-rock Rock3 SiteC)
    (at-rock Rock4 SiteD)
    (at-rock Rock5 SiteF)

    ;; Two-way routes
    (connected Base SiteA)
    (connected SiteA Base)
    (connected Base SiteB)
    (connected SiteB Base)
    (connected SiteA SiteC)
    (connected SiteC SiteA)
    (connected SiteB SiteD)
    (connected SiteD SiteB)
    (connected SiteC SiteE)
    (connected SiteE SiteC)
    (connected SiteD SiteE)
    (connected SiteE SiteD)
    (connected SiteE SiteF)
    (connected SiteF SiteE)

    ;; One-way route
    (connected SiteC SiteD)
  )
  (:goal
    (and
      (at-rover Base)
      (empty Bay1)
      (empty Bay2)
      (at-rock Rock1 Base)
      (at-rock Rock2 Base)
      (at-rock Rock3 Base)
      (at-rock Rock4 Base)
      (at-rock Rock5 Base)
    )
  )
)
