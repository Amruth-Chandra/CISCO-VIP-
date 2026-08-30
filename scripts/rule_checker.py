"""Deterministic evidence checker for the NetSage AI lab-case dataset."""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any


REQUIRED_COLUMNS = {
    "case_id",
    "symptom",
    "topology_note",
    "show_outputs",
    "expected_fault",
    "osi_layer",
    "concept",
    "severity",
}


def finding(rule: str, severity: str, evidence: str, suggestion: str) -> dict[str, str]:
    return {
        "rule": rule,
        "severity": severity,
        "evidence": evidence,
        "suggestion": suggestion,
    }


def check_case(case: dict[str, str]) -> list[dict[str, str]]:
    """Return reproducible findings from explicit case evidence only."""
    text = " ".join(case.get(key, "") for key in ("title", "symptom", "topology_note", "show_outputs")).lower()
    findings: list[dict[str, str]] = []

    # Each host label is matched with its configured address. Repeated addresses
    # assigned to different hosts are a deterministic duplicate-IP finding.
    host_ips = re.findall(
        r"\b(PC\d+|host\s+\w+)\b[^\n]{0,120}?(?:ip address|ip)\s*[:=]\s*((?:\d{1,3}\.){3}\d{1,3})",
        text,
        flags=re.IGNORECASE,
    )
    addresses: dict[str, set[str]] = {}
    for host, address in host_ips:
        addresses.setdefault(address, set()).add(host.lower())
    duplicated = [address for address, hosts in addresses.items() if len(hosts) > 1]
    if duplicated:
        findings.append(finding("duplicate_ip_address", "High", f"Multiple hosts use {', '.join(duplicated)}.", "Assign unique addresses to each host, then verify with ping and arp -a."))

    if "administratively down" in text or "shutdown" in text:
        findings.append(finding("interface_shutdown", "High", "Interface state is administratively down.", "Inspect the interface configuration and run no shutdown when it is intended to be active."))
    if "no dhcp pool" in text or "dhcp pool is missing" in text:
        findings.append(finding("dhcp_pool_missing_or_unavailable", "High", "The client has an APIPA address or the DHCP pool is absent.", "Check show ip dhcp pool and verify the pool network and default-router."))
    if "pool is exhausted" in text or "no available addresses" in text:
        findings.append(finding("dhcp_address_pool_exhausted", "Medium", "The DHCP pool has no available leases.", "Review excluded addresses and active bindings, then expand the usable pool."))
    if "wrong dhcp network" in text:
        findings.append(finding("dhcp_network_mismatch", "High", "The DHCP pool network does not match the router's LAN interface.", "Set the DHCP network and default-router to the connected LAN subnet."))
    if "wrong dhcp gateway" in text:
        findings.append(finding("dhcp_gateway_mismatch", "High", "The DHCP pool advertises a gateway that differs from the router LAN interface.", "Set default-router to the LAN interface address."))
    if "wrong default gateway" in text or "default gateway: 192.168.2.1" in text:
        findings.append(finding("gateway_mismatch", "High", "The default gateway is not in the endpoint's local subnet.", "Set the gateway to the router interface address for the local subnet."))
    if "incorrect subnet mask" in text or "subnet mask: 255.255.0.0" in text:
        findings.append(finding("subnet_mask_mismatch", "High", "The evidence identifies a subnet-mask mismatch.", "Set the endpoint mask to the subnet mask used by the LAN."))
    if "different network from pc2" in text or "wrong ip address" in text or "ip from a different network" in text:
        findings.append(finding("ip_address_mismatch", "High", "An endpoint address is in the wrong network.", "Assign an unused address from the expected subnet."))
    if "vlan 10 is missing" in text:
        findings.append(finding("missing_vlan", "High", "VLAN 10 is absent from the switch configuration.", "Create VLAN 10 and verify the access-port assignment."))
    if "wrong access vlan" in text or "appears under vlan 20 instead of vlan 10" in text:
        findings.append(finding("access_vlan_mismatch", "Medium", "The access port is assigned to a VLAN other than the expected VLAN.", "Set the access port to the required VLAN and verify with show vlan brief."))
    if "not configured as a trunk" in text or "not listed as an active trunk" in text:
        findings.append(finding("trunk_not_configured", "High", "The inter-switch link is not operating as a trunk.", "Configure both link ends with switchport mode trunk."))
    if "not allowed" in text and "trunk" in text:
        findings.append(finding("trunk_vlan_not_allowed", "High", "A required VLAN is not allowed on the trunk.", "Allow the required VLAN on both sides of the trunk."))
    if "subinterface" in text and ("is missing" in text or "is removed" in text):
        findings.append(finding("missing_router_subinterface", "High", "A router-on-a-stick subinterface is missing.", "Create the subinterface with the correct dot1Q VLAN and gateway address."))
    if "encapsulation dot1q 30" in text and "vlan 20" in text:
        findings.append(finding("dot1q_vlan_mismatch", "High", "G0/0.20 uses dot1Q VLAN 30 instead of VLAN 20.", "Set encapsulation dot1Q 20 on G0/0.20."))
    if "static route" in text and ("incorrect" in text or "wrong" in text):
        findings.append(finding("static_route_mismatch", "High", "The static route destination or next hop is incorrect.", "Verify the destination network, mask, and next-hop address with show ip route."))
    if "missing route" in text:
        findings.append(finding("missing_route", "High", "The routing table has no route to the required remote network.", "Add the correct static or dynamic route, then verify with show ip route."))
    if "acl" in text and ("wrong interface" in text or "wrong router interface" in text):
        findings.append(finding("acl_applied_to_wrong_interface", "High", "The ACL is applied on the wrong interface or in the wrong direction.", "Apply the ACL to the intended traffic path and direction."))
    if "deny rule appears before" in text:
        findings.append(finding("acl_rule_order", "High", "A deny ACE is matched before the required permit ACE.", "Place the specific permit ACE before the broader deny ACE."))
    if "nat inside/outside roles are reversed" in text:
        findings.append(finding("nat_inside_outside_mismatch", "High", "NAT inside/outside roles are reversed.", "Set ip nat inside on the LAN interface and ip nat outside on the external interface."))
    if "nat acl matches the wrong network" in text:
        findings.append(finding("nat_acl_mismatch", "High", "The NAT ACL does not match the private LAN.", "Update the ACL to permit the actual inside subnet."))
    if "nat missing" in text:
        findings.append(finding("nat_not_configured", "High", "The case identifies NAT as absent for private-to-external traffic.", "Configure NAT inside, NAT outside, and a matching translation rule."))

    return findings


def check_dataset(csv_path: Path) -> dict[str, Any]:
    with csv_path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = set(reader.fieldnames or [])
        missing_columns = sorted(REQUIRED_COLUMNS - columns)
        cases = list(reader)

    results = []
    for case in cases:
        missing_fields = [name for name in sorted(REQUIRED_COLUMNS) if not case.get(name, "").strip()]
        results.append({
            "case_id": case.get("case_id", ""),
            "title": case.get("title", ""),
            "missing_fields": missing_fields,
            "findings": check_case(case),
        })

    return {
        "dataset": str(csv_path),
        "case_count": len(cases),
        "missing_columns": missing_columns,
        "cases": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic checks against NetSage AI cases.")
    parser.add_argument("csv_path", nargs="?", default=Path(__file__).parents[1] / "data" / "cases.csv", type=Path)
    parser.add_argument("--output", type=Path, help="Optional JSON output file.")
    args = parser.parse_args()

    result = check_dataset(args.csv_path)
    payload = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
