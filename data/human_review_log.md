# NetSage AI - Human Review Log

**Reviewed by:** Team NetSage (2 members)
**Review Period:** August 2026
**Purpose:** We went through the AI diagnoses one by one to see where it nailed it, where it was close but needed a tweak, and where it was way off base. The human-in-the-loop rule exists for good reason.

> Each entry records what the AI said, what we decided, and what the actual fix was.
> Decisions: **Accepted** (AI correct), **Edited** (right area, wrong detail), **Rejected** (missed completely).

---

## Case 1 - Wrong IP Address

**Reviewed:** 26 Aug 2026, 10:12 AM
**Decision:** Edited (AI had wrong direction)

### What the AI Said
The model flagged a **subnet mask mismatch** as the root cause. Its logic: PC1 at 192.168.2.10 and PC2 at 192.168.1.20 must mean the mask is too narrow, so it suggested widening to 255.255.0.0.
- Confidence: medium-low (0.45)
- Evidence cited: ipconfig showing 192.168.2.10/24

### Our Correction
The subnet mask 255.255.255.0 was perfectly correct - that was never the issue. What the AI completely missed is that the **IP address itself is wrong**. PC1 was assigned 192.168.2.10 but it belongs on the 192.168.1.0/24 network. The fix is reassigning PC1 a valid address like 192.168.1.10. The AI fixated on the mask when it should have cross-checked the host IP against the intended subnet first. This is a classic beginner mistake in diagnosis - always verify the IP assignment before looking at the mask.

*Takeaway: When two hosts cannot communicate, verify the IP first, then the mask.*

---

## Case 3 - Wrong Default Gateway

**Reviewed:** 26 Aug 2026, 10:28 AM
**Decision:** Rejected (completely wrong area)

### What the AI Said
PC1 could not ping PC2 on a different subnet. The AI guessed the router was missing a **static route** to 192.168.2.0/24 and recommended adding ip route on Router1.
- Confidence: low (0.38)
- Evidence: Ping timeout only. AI flagged needing more evidence but still led with a router fix.

### Our Correction
We ran ipconfig on PC1 and immediately spotted Default Gateway: 192.168.2.1 - a gateway on a completely different subnet from PC1 own address. The router routing table was healthy. The fault was entirely on the end device. PC1 was pointing at a gateway it could never directly reach. The AI went looking for trouble on the router when the problem was on the PC the whole time. Fix: Set PC1 default gateway to 192.168.1.1.

*The clue was in ipconfig the whole time. Always check host settings before touching the router.*

---

## Case 5 - Missing VLAN

**Reviewed:** 26 Aug 2026, 10:45 AM
**Decision:** Edited (right problem area, wrong fix)

### What the AI Said
PC1 on VLAN 10 could not communicate. The AI saw VLAN 10 missing from show vlan brief and concluded the **access port was assigned to the wrong VLAN**. It suggested: switchport access vlan 20 on Fa0/1.
- Confidence: medium (0.52)
- Evidence: show vlan brief missing VLAN 10, port Fa0/1 in VLAN 1

### Our Correction
The AI correctly noticed that VLAN 10 was absent from the switch, but completely misread what that implies. The port should be on VLAN 10 - that is intentional and correct. The problem is that **VLAN 10 was never created** (or was deleted). Moving the port to VLAN 20 would make things worse. The fix is to create VLAN 10: vlan 10 then name STAFF. Once the VLAN exists, everything works. The AI should have distinguished between a missing VLAN and a wrongly assigned port - those require opposite fixes.

*A missing VLAN in show vlan brief means CREATE the VLAN, not reassign the port.*

---

## Case 7 - Trunk Configuration Problem

**Reviewed:** 26 Aug 2026, 11:05 AM
**Decision:** Accepted (AI nailed it)

### What the AI Said
PC1 and PC2 both in VLAN 10 but on different switches could not communicate. The AI checked show interfaces trunk and Fa0/24 was not listed - running in access mode. It diagnosed **trunk not configured** and recommended switchport mode trunk on both switches.
- Confidence: high (0.78)
- Evidence: Empty trunk output, access mode confirmed on the inter-switch link

### Our Notes
This was a satisfying moment - the AI just got it completely right. We verified ourselves: Fa0/24 was in access mode, VLAN 10 traffic could not cross switches, applying switchport mode trunk on both ends fixed it immediately. When the model has high confidence and backs it with solid evidence, it is usually worth trusting.

*High confidence plus solid evidence = trust the AI this time.*

---

## Case 10 - Missing Subinterface

**Reviewed:** 26 Aug 2026, 11:22 AM
**Decision:** Rejected (AI returned nothing useful)

### What the AI Said
The AI returned a blank diagnosis - it said no evidence was provided and asked us to submit show command output before proceeding.
- Confidence: 0.00
- Evidence: None submitted
- Output: Please provide show command output

### Our Correction
The AI was technically not wrong that no evidence was given, but we count this as a rejection because it offered zero guidance. The real fault is a **missing router subinterface G0/0.20 for VLAN 20**. This is a router-on-a-stick setup where each VLAN needs its own subinterface.

To diagnose this correctly you need two commands:
1. show ip interface brief - reveals G0/0.10 is present but G0/0.20 is completely absent
2. show running-config - confirms G0/0.10 has encapsulation dot1Q 10, while G0/0.20 does not exist at all

Without show ip interface brief you would never know a subinterface is missing, because the physical G0/0 still shows as up/up. The missing subinterface is invisible from the physical interface alone. Fix: interface g0/0.20 then encapsulation dot1Q 20 then ip address 192.168.20.1 255.255.255.0.

*Always submit show ip interface brief and show running-config for inter-VLAN routing cases.*

---

## Case 13 - Wrong DHCP Network

**Reviewed:** 26 Aug 2026, 11:38 AM
**Decision:** Rejected (wrong diagnosis from correct evidence)

### What the AI Said
PC1 had APIPA address 169.254.12.5. The AI saw show ip dhcp pool and concluded the **DHCP pool was completely missing**, suggesting creating a brand new pool for 192.168.10.0/24.
- Confidence: medium-high (0.61) - unusually confident, but wrong
- Evidence: APIPA on PC1, dhcp pool output

### Our Correction
There is already a DHCP pool - it is just aimed at the wrong network. show running-config | section dhcp makes this immediately obvious: the pool is defined for 192.168.20.0/24 while the router LAN interface sits on 192.168.10.0/24. The AI saw APIPA, assumed no pool, and jumped to creating a new one. That would have left two conflicting pools running simultaneously. The correct fix is to modify the existing pool network statement to 192.168.10.0 255.255.255.0. One line change, not a new pool.

*APIPA does not always mean the pool is missing. Check show running-config | section dhcp before creating anything new.*

---

## Case 23 - ACL Blocking Traffic

**Reviewed:** 26 Aug 2026, 11:55 AM
**Decision:** Edited (looked at the wrong protocol entirely)

### What the AI Said
PC1 could not reach the server. The AI saw show ip nat translations was empty and concluded **NAT was missing** as the root cause. It suggested configuring NAT overload on the WAN interface.
- Confidence: low (0.29) - even the AI was not sure
- Evidence: Empty NAT translation table

### Our Correction
This is a purely internal network - both hosts are on private subnets. NAT has nothing to do with it. The real problem is an **ACL named BLOCK_LAN** applied inbound on G0/0, containing deny ip 192.168.10.0 0.0.0.255 any. show access-lists shows 12 match hits on that deny statement - rock solid evidence. The AI completely ignored ACL output and chased an irrelevant empty NAT table instead. Fix: remove the deny entry from BLOCK_LAN or insert a permit above it.

*When traffic is mysteriously dropped with no routing issue, always check show access-lists and look for applied ACLs before touching NAT.*

---

## Lessons Learned

After reviewing all 7 cases as a team, here is what stood out:

- **APIPA does not mean the pool is missing.** The AI assumed 169.254.x.x always equals no DHCP pool. In reality it often means the pool exists but is configured for the wrong subnet. Always run show running-config | section dhcp before creating a new pool.

- **Start with the client, not the router.** In two separate cases the AI went looking for router-side problems when the issue was entirely on the end device. Running ipconfig on the PC should be step one for any Layer 3 complaint.

- **Low AI confidence is a real warning sign.** Both cases where the AI scored below 0.35 confidence turned out to be completely wrong. If the model is not sure, we definitely need to investigate more carefully before accepting anything.

- **Missing does not mean misconfigured.** The AI saw VLAN 10 absent and assumed the port was wrongly assigned. But the port was correct - the VLAN simply did not exist. Create the VLAN first, reassign the port only if the assignment is actually wrong.
