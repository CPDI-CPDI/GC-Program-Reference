"""
Organizations deliberately excluded from resolution pending upstream
machinery-of-government clarification. Each entry needs a reason and
a way to revisit it later -- this is not a permanent decision.
"""

class ExcludedOrganizationError(Exception):
    """Raised when a source row resolves to a known, deliberately-excluded org."""


KNOWN_EXCLUSIONS = {
    ("gc_orgID", 2281): (
        "Office of the Information Commissioner -- shares FAA Schedule I.1 "
        "appropriation grouping (rg=96, infobaseID nominally 256) with OPC, "
        "but has its own Schedule VI reporting identity (InfoBase "
        "organization_id=255). Both are valid depending on context; "
        "excluding until a canonical resolution is confirmed upstream."
    ),
    ("gc_orgID", 2282): (
        "Office of the Privacy Commissioner -- same ambiguity as OIC "
        "(gc_orgID 2281), InfoBase organization_id=349. See that entry."
    ),
}