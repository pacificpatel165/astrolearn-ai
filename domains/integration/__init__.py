"""Integration Domain (Milestone 9).

Owns outbound calls to third-party astronomy content providers — NASA's
APIs, to start. Session 3, Batch 17 is this domain's first slice:
fetching NASA's Astronomy Picture of the Day (APOD).

Same lean shape `domains/ai_intelligence` established: a `ports/`
package (outbound dependencies this domain declares but does not
implement — no `repositories/`, since this domain owns no persisted
state of its own yet) and an `exceptions/` package. No aggregates or
value objects for this first slice — there's no business invariant to
enforce beyond "did the call to NASA succeed," which the port's
exception already covers.
"""
