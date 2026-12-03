"""Short notes in our own words on ArcGIS Enterprise concepts, each tied to the Enterprise chapter it belongs to.
They guide the recommendations and the report. They are not excerpts from the book."""

NOTES = [
    {"id": "portal", "topic": "Portal",
     "note": "The web front door: sign-in, item catalogue, sharing and user management.",
     "chapter": "Enterprise ch.2, ch.6"},
    {"id": "server-roles", "topic": "Server roles",
     "note": "Machines in a site take roles such as hosting, so hosted layers run where the role is assigned.",
     "chapter": "Enterprise ch.2, ch.5"},
    {"id": "data-store", "topic": "Data store",
     "note": "Registered storage the site uses for hosted feature data and cached tiles.",
     "chapter": "Enterprise ch.3, ch.10"},
    {"id": "web-adaptor", "topic": "Web Adaptor",
     "note": "A front layer on IIS or a similar web server that forwards requests to Portal or Server.",
     "chapter": "Enterprise ch.3"},
    {"id": "federation", "topic": "Federation",
     "note": "Ties a server site to a portal so the portal can publish and manage its services.",
     "chapter": "Enterprise ch.3, ch.5"},
    {"id": "security", "topic": "Security",
     "note": "Keep administrative endpoints private, use trusted certificates and limit administrator accounts.",
     "chapter": "Enterprise ch.4"},
    {"id": "publishing", "topic": "Publishing",
     "note": "Publish from a desktop project to a server, then set sharing and check the result.",
     "chapter": "Enterprise ch.9, ch.11"},
    {"id": "sharing", "topic": "Sharing and groups",
     "note": "Items are private, shared with an organisation, or public. Groups carry shared access.",
     "chapter": "Enterprise ch.7, ch.8"},
    {"id": "performance", "topic": "Performance",
     "note": "Watch instance counts and errors per service before adding machines.",
     "chapter": "Enterprise ch.16"},
    {"id": "backup", "topic": "Backup and recovery",
     "note": "Back up the portal and data stores on a schedule and test a restore.",
     "chapter": "Enterprise ch.18"},
    {"id": "patching", "topic": "Patching and upgrades",
     "note": "Patch or upgrade in a planned window, after a backup and a test in a copy of the site.",
     "chapter": "Enterprise ch.19, ch.20"},
]

HANDBOOK_MAP = {
    "contracts": "handbook ch.4 and ch.9 (plane contracts, tool contracts)",
    "gateway": "handbook ch.17 (agent loop, tools, gateway)",
    "loop": "handbook ch.18 (bounded loops)",
    "policy": "handbook ch.21 (policy and permissions)",
    "audit": "handbook ch.23 (evaluation and observability)",
}


def chapters():
    return sorted({note["chapter"] for note in NOTES})
