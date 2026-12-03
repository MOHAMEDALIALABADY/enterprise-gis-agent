"""Plain-text admin report. Input is the sections built by the tools; output names the data source so nobody mistakes a mock run for a live site."""

TITLES = {"inventory": "Inventory", "services": "Service health", "sharing": "Sharing findings"}


def _line(row):
    return "- " + "; ".join(f"{k}: {v}" for k, v in row.items() if k != "kind")


def render(sections, source):
    lines = [f"Enterprise GIS admin report (data source: {source})", ""]
    for key in ("inventory", "services", "sharing"):
        rows = sections.get(key, [])
        lines.append(f"{TITLES[key]} ({len(rows)})")
        if rows:
            lines.extend(_line(row) for row in rows)
        else:
            lines.append("- none")
        lines.append("")
    if source == "mock":
        lines.append("Note: this run used the sample inventory, not a live site.")
    return "\n".join(lines).rstrip() + "\n"


def section(title, rows):
    """A titled block for a plan or recommendation, appended to the report text."""
    lines = [title]
    if rows:
        lines.extend(_line(row) for row in rows)
    else:
        lines.append("- none")
    return "\n".join(lines) + "\n"
