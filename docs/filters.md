# UCDP API Filters (v26.1, CAA 7 Dec)

1. GED Events 
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Id | int | yes | event id |
| Country | int | yes | Gleditsch-Ward code (country_id) |
| Geography | str | no | "lat lon,lat lon", SW corner first |
| StartDate | str | no | YYYY-MM-DD, filters on date_end |
| EndDate | str | no | YYYY-MM-DD, filters on date_end |
| TypeOfViolence | int | yes | 1, 2 or 3 |
| Dyad | int | yes | new-format dyad id |
| Actor | int | yes | side_a or side_b new id |

2. ucdpprioconflict 
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Country | int | yes | Gleditsch and Ward country codes, the location of incompatibility |
| Conflict | int | yes | Conflict id |
| Year | int | yes | YYYY |
| ConflictIncompatibility | int | yes |  |
| ConflictType | int | yes |  |

3. dyadic 
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Dyad | int | yes |  |
| Conflict | int | yes | Conflict id (tested) |
| Country | int | yes | Gleditsch and Ward country codes, the location of incompatibility |
| Year | int | yes | YYYY |
| ConflictIncompatibility | int | yes |  |
| ConflictType | int | yes |  |
#dyad = actor_id variable
#Blank row filters on conflict_id

4. battledeaths  
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Dyad | int |  |  |
| Conflict | int | yes | Conflict id |
| Country | int | yes | Gleditsch and Ward country codes, event_loc |
| Year | int | yes | YYYY |
| ConflictIncompatibility | int | yes |  |
| ConflictType | int | yes |  |

5. nonstate 
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Country | int | yes | Gleditsch and Ward country codes, event_loc |
| Conflict | int | yes | Conflict id |
| org | int | yes |  |
| Year | int | yes | YYYY |

6. onesided 
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Dyad | int |  |  | 
| Country | int | yes | Gleditsch and Ward country codes, event_loc |
| Year | int | yes | YYYY |

7. organizedviolencecy
| Filter | Type | Multiple | Notes |
| --- | --- | --- | --- |
| Country | str | yes | Country name |
| Country_Id | int | yes | Numeric country identifier |
| Year | int | yes | YYYY |
| Region | str | yes | Geographic region |
| Govt_name | str | no | Government actor name |
| Sb_exist | int | no | 0/1 — state-based violence present | 
| Sb_intrastate_exist | int | no | 0/1 — intrastate state-based violence present |
| Sb_interstate_exist | int | no | 0/1 — interstate state-based violence present |
| Ns_exist | int | no | 0/1 — non-state conflict present |
| Os_exist | int | no | 0/1 — one-sided violence present |

**Server bug (tested 10 December 2026):** combining `Country_Id` with a long list of years
returns HTTP 400 with an SQL error (`Invalid usage of the option NEXT in the FETCH statement`).
`Country_Id=625&Year=2015,...,2024` fails; `Country_Id=625&Year=2023,2024` works, and each
filter works on its own. `get_organized_violence` therefore sends only `Country_Id` when both
are given and filters the years locally.

