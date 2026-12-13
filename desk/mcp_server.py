"""The desk over MCP, read-only: a client's engineer or the implementation manager asks in plain language
("what blocks Valdora's go-live?") from any MCP client, and gets computed answers with row ids.

  python -m desk.mcp_server      (stdio)

No tool here confirms, approves or changes anything. Those stay on the command line, with a person's name.
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import data, readiness, report
from . import plan as planning

mcp = FastMCP("carf-implementation-desk")


@mcp.tool()
def list_clients() -> list[dict]:
    """Every client with its stage, filing deadline and today's go/no-go."""
    out = []
    for cid in data.client_ids():
        c = report.client(cid)
        out.append({"id": cid, "name": c["name"], "stage": c["plan"]["stage"], "deadline": c["forecast"]["deadline"],
                    "decision": c["decision"], "ready_p85": c["forecast"]["ready_p85"]})
    return out


@mcp.tool()
def blockers(client: str) -> dict:
    """What blocks a client's go-live: failing gates and blocking findings, each with example row ids."""
    c = report.client(client)
    return {"decision": c["decision"], "failing_gates": [g for g in c["gates"] if g["status"] == "fail"],
            "blocking_findings": [f for f in c["readiness"]["findings"] if f["blocking"]]}


@mcp.tool()
def forecast(client: str) -> dict:
    """When the client is likely to be ready (50% and 85%), against its cutoff and filing deadline."""
    r = readiness.run(client)
    return planning.forecast(client, r["findings"])


@mcp.tool()
def product_feedback() -> list[dict]:
    """Findings that recur across clients, as asks for the product team, most clients and soonest deadline first."""
    return planning.feedback({c: readiness.run(c) for c in data.client_ids()})


if __name__ == "__main__":
    mcp.run()
