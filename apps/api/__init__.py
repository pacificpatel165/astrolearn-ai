"""apps/api — Story 04's Application Foundation: the HTTP entrypoint.

Same relationship to the domain as apps/identity/: this layer orchestrates
and exposes, it never contains business rules. A router here does exactly
three things — parse/validate the HTTP request into a use case Request,
call a composition-root `build_*` function to get a fully wired use case,
and translate the Result (or a raised domain exception) back into an HTTP
response. Every actual business decision still lives in domains/identity/
and was already built and tested long before this layer existed.
"""
