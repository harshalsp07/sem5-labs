(define (problem mars-rover-extended)
  (:domain mars-rover)
  (:objects
    Base SiteA SiteB SiteC SiteD SiteE SiteF - location
    Rock1 Rock2 Rock3 Rock4 Rock5 Rock6 Rock7 - rock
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
    (is-soft Rock6)
    (is-hard Rock7)

    (at-rock Rock1 SiteA)
    (at-rock Rock2 SiteB)
    (at-rock Rock3 SiteC)
    (at-rock Rock4 SiteD)
    (at-rock Rock5 SiteF)
    (at-rock Rock6 SiteE)
    (at-rock Rock7 SiteF)

    ;; Two-way routes (Base <-> SiteB closed by dust storm)
    (connected Base SiteA)
    (connected SiteA Base)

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
      (at-rock Rock6 Base)
      (at-rock Rock7 Base)
    )
  )
)
