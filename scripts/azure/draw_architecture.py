#!/usr/bin/env python3
"""Generate the Azure bonus architecture diagram (SVG source + 2x PNG render).

Run: python scripts/azure/draw_architecture.py
Outputs:
  - docs/azure-evidence/architecture-azure.svg
  - docs/azure-evidence/architecture-azure.png
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

SVG_OUT = Path("docs/azure-evidence/architecture-azure.svg")
PNG_OUT = Path("docs/azure-evidence/architecture-azure.png")

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 1040" width="1520" height="1040" font-family="'Segoe UI', Arial, sans-serif">
  <defs>
    <marker id="arr-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#1565c0"/>
    </marker>
    <marker id="arr-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#c62828"/>
    </marker>
    <marker id="arr-purple" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#6a1b9a"/>
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2e7d32"/>
    </marker>
    <marker id="arr-orange" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#ef6c00"/>
    </marker>
    <marker id="arr-gray" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#37474f"/>
    </marker>
  </defs>

  <!-- White Canvas -->
  <rect width="1520" height="1040" fill="#ffffff"/>

  <!-- Diagram Title -->
  <text x="28" y="34" font-size="22" font-weight="700" fill="#0d3b66">PUBG Oracle — Microsoft Azure Deployment Architecture (CSE363)</text>
  <text x="28" y="56" font-size="13" fill="#455a64">Resource Group: rg-pubg-oracle-azure  |  Region: Spain Central  |  Tags: project=cse363-bonus, owner=student  |  11 Resources</text>

  <!-- External Actors (y=74..136) positioned to enter clean open gutters -->
  <rect x="440" y="74" width="230" height="62" rx="8" fill="#ffffff" stroke="#1565c0" stroke-width="2"/>
  <text x="555" y="98" font-size="14" font-weight="700" text-anchor="middle" fill="#0d3b66">Browser &amp; MCP Clients</text>
  <text x="555" y="118" font-size="12" text-anchor="middle" fill="#37474f">HTTPS :443 / HTTP :80 (Internet)</text>

  <rect x="705" y="74" width="268" height="62" rx="8" fill="#ffffff" stroke="#c62828" stroke-width="2"/>
  <text x="839" y="98" font-size="14" font-weight="700" text-anchor="middle" fill="#b71c1c">Admin SSH Workstation</text>
  <text x="839" y="118" font-size="11.5" text-anchor="middle" fill="#37474f">ed25519 key-only, source 196.155.70.181/32</text>

  <rect x="1095" y="74" width="380" height="62" rx="8" fill="#ffffff" stroke="#2e7d32" stroke-width="2"/>
  <text x="1285" y="98" font-size="14" font-weight="700" text-anchor="middle" fill="#1b5e20">External SAS Client</text>
  <text x="1285" y="118" font-size="11.5" text-anchor="middle" fill="#37474f">GET+SAS 200 | No SAS 409 | PUT 403 | Expired 403</text>

  <!-- Resource Group Outer Container (x=24..1496, y=170..960) -->
  <rect x="24" y="170" width="1472" height="790" rx="12" fill="#f3f8fe" stroke="#1565c0" stroke-width="2.4"/>
  <text x="42" y="195" font-size="14.5" font-weight="700" fill="#1565c0">Resource Group: rg-pubg-oracle-azure</text>
  <text x="328" y="195" font-size="12" fill="#546e7a">(project=cse363-bonus, owner=student)</text>

  <!-- VNet Container (x=42..982, y=212..674) -->
  <rect x="42" y="212" width="940" height="462" rx="10" fill="#e1effe" stroke="#1565c0" stroke-width="1.8"/>
  <text x="60" y="236" font-size="14" font-weight="700" fill="#0d47a1">Virtual Network: vnet-pubg  (10.20.0.0/16)</text>

  <!-- Private Subnet (x=60..298, y=252..656) -->
  <rect x="60" y="252" width="238" height="404" rx="8" fill="#fdecea" stroke="#c62828" stroke-width="1.6"/>
  <text x="179" y="274" font-size="13" font-weight="700" text-anchor="middle" fill="#b71c1c">snet-private (10.20.2.0/24)</text>

  <rect x="76" y="290" width="206" height="156" rx="6" fill="#ffffff" stroke="#c62828" stroke-width="1.4"/>
  <text x="179" y="311" font-size="12.5" font-weight="700" text-anchor="middle" fill="#212121">NSG: nsg-private</text>
  <text x="88" y="333" font-size="11" fill="#1b5e20" font-weight="600">100 Allow TCP 5432</text>
  <text x="98" y="349" font-size="11" fill="#37474f">Source: 10.20.1.0/24 only</text>
  <text x="88" y="372" font-size="11" fill="#b71c1c" font-weight="600">200 Deny All Inbound</text>
  <text x="98" y="388" font-size="11" fill="#37474f">Source: Internet</text>
  <text x="88" y="411" font-size="10.5" fill="#546e7a">65500 DenyAllInBound (default)</text>
  <text x="88" y="429" font-size="10.5" fill="#546e7a">No public IP / No NAT Gateway</text>

  <rect x="76" y="464" width="206" height="174" rx="6" fill="#fff8f7" stroke="#c62828" stroke-width="1.3" stroke-dasharray="6 4"/>
  <text x="179" y="486" font-size="12.5" font-weight="700" text-anchor="middle" fill="#b71c1c">Reserved DB Tier (Empty)</text>
  <text x="88" y="510" font-size="11" fill="#37474f">• No VM deployed here in this</text>
  <text x="96" y="526" font-size="11" fill="#37474f">budget setup (avoids 2nd VM)</text>
  <text x="88" y="550" font-size="11" fill="#37474f">• PostgreSQL runs inside</text>
  <text x="96" y="566" font-size="11" fill="#37474f">container db:5432 on</text>
  <text x="96" y="582" font-size="11" fill="#37474f">vm-pubg-oracle (snet-public)</text>
  <text x="88" y="608" font-size="10.5" fill="#616161">Port 5432 unpublished outside</text>

  <!-- Public Subnet (x=316..964, y=252..656) -->
  <rect x="316" y="252" width="648" height="404" rx="8" fill="#e8f5e9" stroke="#2e7d32" stroke-width="1.6"/>
  <text x="334" y="274" font-size="13" font-weight="700" fill="#1b5e20">snet-public (10.20.1.0/24)</text>

  <!-- pip-pubg-oracle (x=334..616, y=290..366) -->
  <rect x="334" y="290" width="282" height="76" rx="6" fill="#ffffff" stroke="#ef6c00" stroke-width="1.6"/>
  <text x="475" y="311" font-size="12.5" font-weight="700" text-anchor="middle" fill="#e65100">pip-pubg-oracle (Standard Static)</text>
  <text x="475" y="330" font-size="11.5" text-anchor="middle" fill="#212121">IP: 158.158.53.29 (kept on deallocate)</text>
  <text x="475" y="348" font-size="10.5" text-anchor="middle" fill="#455a64">pubg-oracle-az.spaincentral.cloudapp.azure.com</text>

  <!-- nsg-public (x=634..946, y=290..366) -->
  <rect x="634" y="290" width="312" height="76" rx="6" fill="#ffffff" stroke="#c62828" stroke-width="1.6"/>
  <text x="790" y="310" font-size="12.5" font-weight="700" text-anchor="middle" fill="#b71c1c">NSG: nsg-public (Subnet &amp; NIC)</text>
  <text x="646" y="328" font-size="10.5" fill="#1b5e20">100 allow-http (:80)  |  110 allow-https (:443)</text>
  <text x="646" y="344" font-size="10.5" fill="#0d47a1">120 allow-ssh-admin-ip (:22 from admin /32)</text>
  <text x="646" y="359" font-size="10.5" fill="#b71c1c">4000 deny-all-inbound (*)</text>

  <!-- NIC box (x=410..870, y=384..420) -->
  <rect x="410" y="384" width="460" height="36" rx="6" fill="#ffffff" stroke="#1565c0" stroke-width="1.4"/>
  <text x="640" y="407" font-size="12" font-weight="700" text-anchor="middle" fill="#0d47a1">NIC: vm-pubg-oracleVMNic  (10.20.1.4  |  Attached: pip-pubg-oracle)</text>

  <!-- VM Box (x=334..946, y=438..642) -->
  <rect x="334" y="438" width="612" height="204" rx="8" fill="#fff8e1" stroke="#f57c00" stroke-width="2"/>
  <text x="350" y="459" font-size="13" font-weight="700" fill="#e65100">VM: vm-pubg-oracle  (Standard_B2als_v2 • 2 vCPU, 4 GiB • Ubuntu 24.04 LTS • Spain Central)</text>
  <text x="350" y="477" font-size="11" fill="#455a64">OS Disk: osdisk-vm-pubg-oracle (30 GiB SSD)  |  Swap: 2 GiB  |  Docker Compose Internal Network</text>

  <!-- 4 Containers Ordered Left->Right: caddy -> mcp -> api -> db so arrows never cross boxes! -->
  <rect x="350" y="502" width="122" height="90" rx="6" fill="#ffffff" stroke="#2e7d32" stroke-width="1.5"/>
  <text x="411" y="522" font-size="12" font-weight="700" text-anchor="middle" fill="#1b5e20">caddy</text>
  <text x="411" y="540" font-size="10.5" text-anchor="middle" fill="#37474f">Publishes :80/:443</text>
  <text x="411" y="556" font-size="10.5" text-anchor="middle" fill="#37474f">Let's Encrypt TLS</text>
  <text x="411" y="572" font-size="10.5" text-anchor="middle" fill="#37474f">403 internal</text>

  <rect x="502" y="502" width="124" height="90" rx="6" fill="#ffffff" stroke="#6a1b9a" stroke-width="1.5"/>
  <text x="564" y="522" font-size="12" font-weight="700" text-anchor="middle" fill="#4a148c">mcp :8001</text>
  <text x="564" y="540" font-size="10.5" text-anchor="middle" fill="#37474f">Streamable HTTP</text>
  <text x="564" y="556" font-size="10.5" text-anchor="middle" fill="#37474f">Bearer SHA-256</text>
  <text x="564" y="572" font-size="10.5" text-anchor="middle" fill="#37474f">No DB access</text>

  <rect x="656" y="502" width="124" height="90" rx="6" fill="#ffffff" stroke="#1565c0" stroke-width="1.5"/>
  <text x="718" y="522" font-size="12" font-weight="700" text-anchor="middle" fill="#0d47a1">api :8000</text>
  <text x="718" y="540" font-size="10.5" text-anchor="middle" fill="#37474f">FastAPI + ML</text>
  <text x="718" y="556" font-size="10.5" text-anchor="middle" fill="#37474f">56,017 listings</text>
  <text x="718" y="572" font-size="10.5" text-anchor="middle" fill="#37474f">Unpublished out</text>

  <rect x="810" y="502" width="120" height="90" rx="6" fill="#ffffff" stroke="#00695c" stroke-width="1.5"/>
  <text x="870" y="522" font-size="12" font-weight="700" text-anchor="middle" fill="#004d40">db :5432</text>
  <text x="870" y="540" font-size="10.5" text-anchor="middle" fill="#37474f">PostgreSQL 16</text>
  <text x="870" y="556" font-size="10.5" text-anchor="middle" fill="#37474f">/data/postgres</text>
  <text x="870" y="572" font-size="10.5" text-anchor="middle" fill="#37474f">Never published</text>

  <!-- Internal Container Arrows (completely unobstructed!) -->
  <line x1="472" y1="547" x2="500" y2="547" stroke="#37474f" stroke-width="1.6" marker-end="url(#arr-gray)"/>
  <line x1="626" y1="547" x2="654" y2="547" stroke="#6a1b9a" stroke-width="1.6" marker-end="url(#arr-purple)"/>
  <line x1="780" y1="547" x2="808" y2="547" stroke="#37474f" stroke-width="1.6" marker-end="url(#arr-gray)"/>
  <!-- caddy -> api clean overhead bypass path in gap y=488..502 -->
  <path d="M 411 502 L 411 490 L 718 490 L 718 500" fill="none" stroke="#37474f" stroke-width="1.5" marker-end="url(#arr-gray)"/>

  <!-- Host mount & profile line cleanly wrapped inside VM box -->
  <text x="350" y="614" font-size="10.5" font-weight="600" fill="#5d4037">Host LUN Mounts (fstab nofail):  /dev/disk/azure/scsi1/lun0 → /data   |   /dev/disk/azure/scsi1/lun1 → /restore</text>
  <text x="350" y="630" font-size="10" fill="#6d4c41">Compose profiles bot &amp; scheduler disabled (no Telegram/LLM keys deployed on Azure VM)</text>

  <!-- Bottom Left Row: Managed Disks + Snapshot (y=738..914) -->
  <rect x="60" y="738" width="275" height="176" rx="8" fill="#f3e5f5" stroke="#6a1b9a" stroke-width="1.8"/>
  <text x="197" y="762" font-size="13.5" font-weight="700" text-anchor="middle" fill="#4a148c">disk-pubg-data (LUN 0)</text>
  <text x="74" y="786" font-size="11.5" fill="#212121">• 4 GiB StandardSSD_LRS (E1)</text>
  <text x="74" y="806" font-size="11.5" font-weight="700" fill="#4a148c">• /dev/disk/azure/scsi1/lun0 → /data</text>
  <text x="74" y="826" font-size="11.5" fill="#37474f">• ext4, fstab nofail (no UUID mount)</text>
  <text x="74" y="846" font-size="11.5" fill="#37474f">• Holds /data/postgres, models, CSVs</text>
  <text x="74" y="866" font-size="11" fill="#546e7a">• Pre-snapshot marker SHA-256:</text>
  <text x="74" y="883" font-size="10.5" font-family="'Cascadia Mono', Consolas, monospace" fill="#37474f">bdb19517...e9fb6 (restored intact)</text>

  <rect x="382" y="738" width="275" height="176" rx="8" fill="#f3e5f5" stroke="#6a1b9a" stroke-width="1.8"/>
  <text x="519" y="762" font-size="13" font-weight="700" text-anchor="middle" fill="#4a148c">snap-pubg-data-20261205T135716Z</text>
  <text x="396" y="786" font-size="11.5" fill="#212121">• Full snapshot (4 GiB Standard_LRS)</text>
  <text x="396" y="806" font-size="11.5" fill="#37474f">• Taken while db container stopped</text>
  <text x="396" y="824" font-size="11.5" fill="#37474f">  (clean consistent state)</text>
  <text x="396" y="846" font-size="11.5" fill="#37474f">• ProvisioningState: Succeeded</text>
  <text x="396" y="866" font-size="11.5" fill="#37474f">• Cost: $0.145/GiB-mo ($0.58/mo)</text>

  <rect x="704" y="738" width="278" height="176" rx="8" fill="#f3e5f5" stroke="#6a1b9a" stroke-width="1.8"/>
  <text x="843" y="762" font-size="13.5" font-weight="700" text-anchor="middle" fill="#4a148c">disk-pubg-restore (LUN 1)</text>
  <text x="718" y="786" font-size="11.5" fill="#212121">• Created from snapshot (4 GiB SSD)</text>
  <text x="718" y="806" font-size="11.5" font-weight="700" fill="#4a148c">• /dev/disk/azure/scsi1/lun1 → /restore</text>
  <text x="718" y="826" font-size="11" fill="#b71c1c" font-weight="600">• Duplicate ext4 UUID as source disk:</text>
  <text x="718" y="843" font-size="11" fill="#37474f">  LUN paths prevent UUID collision</text>
  <text x="718" y="864" font-size="11" fill="#37474f">• Marker file + DB row verified</text>
  <text x="718" y="882" font-size="11" fill="#37474f">  (--network none temporary DB)</text>

  <!-- Right Cloud Services Column (x=1080..1474) - generous 98px gap from VNet -->
  <!-- Storage Account (y=212..436) -->
  <rect x="1080" y="212" width="394" height="224" rx="8" fill="#e8f5e9" stroke="#2e7d32" stroke-width="1.8"/>
  <text x="1277" y="236" font-size="14" font-weight="700" text-anchor="middle" fill="#1b5e20">Storage Account: stpubgoraclebonus****</text>
  <text x="1096" y="259" font-size="11.5" fill="#37474f">StorageV2 • Standard_LRS • Hot tier • Minimum TLS 1.2</text>
  <text x="1096" y="278" font-size="11.5" fill="#37474f">HTTPS-only enabled • Public blob access disabled</text>

  <rect x="1096" y="294" width="340" height="126" rx="6" fill="#ffffff" stroke="#2e7d32" stroke-width="1.4"/>
  <text x="1266" y="316" font-size="12.5" font-weight="700" text-anchor="middle" fill="#1b5e20">Private Blob Container: backups</text>
  <text x="1110" y="338" font-size="11.5" fill="#37474f">• test-object.txt (100 B, SHA-256 identical)</text>
  <text x="1110" y="358" font-size="11.5" fill="#37474f">• rbac-proof.txt (36 B, --auth-mode login)</text>
  <text x="1110" y="378" font-size="11.5" fill="#37474f">• backups/postgres/pubg_oracle_*.dump (~36 KB)</text>
  <text x="1110" y="399" font-size="11" fill="#546e7a">• Read-only expiring SAS (sig/se masked ****)</text>

  <!-- Managed Identity & RBAC (y=484..674) -->
  <rect x="1080" y="484" width="394" height="190" rx="8" fill="#fff3e0" stroke="#ef6c00" stroke-width="1.8"/>
  <text x="1277" y="508" font-size="14" font-weight="700" text-anchor="middle" fill="#e65100">Managed Identity &amp; Least-Privilege RBAC</text>
  <text x="1096" y="532" font-size="11.5" fill="#212121">• VM System-Assigned Identity: 8532749d...d7bc</text>
  <text x="1096" y="553" font-size="11.5" font-weight="700" fill="#e65100">• Role: Storage Blob Data Contributor (1 role)</text>
  <text x="1096" y="574" font-size="11.5" fill="#37474f">• Scope: Storage Account (container scope failed:</text>
  <text x="1106" y="591" font-size="11" fill="#37474f">ARM MissingSubscription → account fallback)</text>
  <text x="1096" y="613" font-size="11.5" fill="#1b5e20">• Allowed: az login --identity blob upload</text>
  <text x="1096" y="634" font-size="11.5" fill="#b71c1c">• Denied: listKeys &amp; az group show → AuthorizationFailed</text>
  <text x="1096" y="655" font-size="11" fill="#546e7a">• Zero storage keys / connection strings on VM</text>

  <!-- External Port Posture & Cost Governance (y=738..914) -->
  <rect x="1080" y="738" width="394" height="176" rx="8" fill="#eceff1" stroke="#546e7a" stroke-width="1.6"/>
  <text x="1277" y="762" font-size="13.5" font-weight="700" text-anchor="middle" fill="#263238">External Port Posture &amp; Cost Governance</text>
  <text x="1096" y="788" font-size="11.5" fill="#1b5e20">✓ Open publicly: TCP 80, 443  |  Admin only: TCP 22 (/32)</text>
  <text x="1096" y="809" font-size="11.5" fill="#b71c1c">✗ Verified closed externally: TCP 5432, 8000, 8001</text>
  <text x="1096" y="832" font-size="11.5" fill="#212121">• Running cost: ~$42.94/mo ($0.0539/h VM + IP)</text>
  <text x="1096" y="853" font-size="11.5" fill="#0d47a1" font-weight="600">• Deallocated cost: ~$7.24/mo (az vm deallocate stops</text>
  <text x="1106" y="870" font-size="11" fill="#37474f">VM meter; keeps IP, DNS, 3 disks, snapshot &amp; Blob)</text>
  <text x="1096" y="892" font-size="11" fill="#546e7a">• Cleanup script prepared, NOT run before TA grading</text>

  <!-- ========== LABELED ARROWS IN OPEN GUTTERS ONLY ========== -->
  <!-- 1. Browser -> pip-pubg-oracle (enters at x=555, right of snet-public title & RG text!) -->
  <line x1="555" y1="136" x2="555" y2="288" stroke="#1565c0" stroke-width="2" marker-end="url(#arr-blue)"/>
  <rect x="494" y="144" width="122" height="18" rx="4" fill="#ffffff" stroke="#bbdefb"/>
  <text x="555" y="157" font-size="11" font-weight="600" text-anchor="middle" fill="#1565c0">HTTPS :443 / :80</text>

  <!-- 2. SSH Admin -> nsg-public (x=839, pure whitespace above!) -->
  <line x1="839" y1="136" x2="839" y2="288" stroke="#c62828" stroke-width="2" marker-end="url(#arr-red)"/>
  <rect x="767" y="144" width="144" height="18" rx="4" fill="#ffffff" stroke="#ffcdd2"/>
  <text x="839" y="157" font-size="11" font-weight="600" text-anchor="middle" fill="#c62828">SSH :22 (admin /32)</text>

  <!-- 3. pip -> nsg -> NIC -> VM -->
  <line x1="616" y1="328" x2="632" y2="328" stroke="#1565c0" stroke-width="1.8" marker-end="url(#arr-blue)"/>
  <line x1="475" y1="366" x2="475" y2="382" stroke="#1565c0" stroke-width="1.8" marker-end="url(#arr-blue)"/>
  <line x1="790" y1="366" x2="790" y2="382" stroke="#c62828" stroke-width="1.8" marker-end="url(#arr-red)"/>
  <line x1="640" y1="420" x2="640" y2="436" stroke="#1565c0" stroke-width="2" marker-end="url(#arr-blue)"/>

  <!-- 4. VM -> disk-pubg-data (routed cleanly in y=694 gutter BELOW VNet!) -->
  <path d="M 390 642 L 390 704 L 197 704 L 197 736" fill="none" stroke="#6a1b9a" stroke-width="2" marker-end="url(#arr-purple)"/>
  <rect x="218" y="694" width="146" height="20" rx="4" fill="#ffffff" stroke="#e1bee7"/>
  <text x="291" y="708" font-size="10.5" font-weight="700" text-anchor="middle" fill="#6a1b9a">LUN 0 → /data (nofail)</text>

  <!-- 5. disk-pubg-data -> snapshot -> disk-pubg-restore -> VM -->
  <line x1="335" y1="826" x2="380" y2="826" stroke="#6a1b9a" stroke-width="2" marker-end="url(#arr-purple)"/>
  <rect x="331" y="801" width="54" height="16" rx="3" fill="#ffffff"/>
  <text x="358" y="813" font-size="10" font-weight="600" text-anchor="middle" fill="#6a1b9a">snapshot</text>

  <line x1="657" y1="826" x2="702" y2="826" stroke="#6a1b9a" stroke-width="2" marker-end="url(#arr-purple)"/>
  <rect x="653" y="801" width="54" height="16" rx="3" fill="#ffffff"/>
  <text x="680" y="813" font-size="10" font-weight="600" text-anchor="middle" fill="#6a1b9a">restore</text>

  <path d="M 843 738 L 843 644" fill="none" stroke="#6a1b9a" stroke-width="2" marker-end="url(#arr-purple)"/>
  <rect x="763" y="694" width="160" height="20" rx="4" fill="#ffffff" stroke="#e1bee7"/>
  <text x="843" y="708" font-size="10.5" font-weight="700" text-anchor="middle" fill="#6a1b9a">LUN 1 → /restore (nofail)</text>

  <!-- 6. VM -> Storage Account in wide 98px vertical gutter x=982..1080 -->
  <path d="M 946 472 L 1030 472 L 1030 356 L 1078 356" fill="none" stroke="#2e7d32" stroke-width="2" marker-end="url(#arr-green)"/>
  <rect x="986" y="396" width="88" height="30" rx="4" fill="#ffffff" stroke="#c8e6c9"/>
  <text x="1030" y="409" font-size="10" font-weight="700" text-anchor="middle" fill="#2e7d32">pg_dump</text>
  <text x="1030" y="421" font-size="9" text-anchor="middle" fill="#2e7d32">--auth-mode login</text>

  <!-- 7. VM Managed Identity -> RBAC -> Storage Account -->
  <path d="M 946 575 L 1078 575" fill="none" stroke="#ef6c00" stroke-width="2" marker-end="url(#arr-orange)"/>
  <rect x="988" y="551" width="84" height="18" rx="4" fill="#ffffff" stroke="#ffe0b2"/>
  <text x="1030" y="564" font-size="10" font-weight="700" text-anchor="middle" fill="#e65100">identity</text>

  <line x1="1277" y1="484" x2="1277" y2="438" stroke="#ef6c00" stroke-width="2" marker-end="url(#arr-orange)"/>
  <rect x="1187" y="451" width="180" height="18" rx="4" fill="#ffffff" stroke="#ffe0b2"/>
  <text x="1277" y="464" font-size="10.5" font-weight="700" text-anchor="middle" fill="#e65100">RBAC: Blob Data Contributor</text>

  <!-- 8. External SAS Client -> Private Container backups routed cleanly along RIGHT margin x=1456! -->
  <path d="M 1456 136 L 1456 356 L 1438 356" fill="none" stroke="#2e7d32" stroke-width="2" stroke-dasharray="6 3" marker-end="url(#arr-green)"/>
  <rect x="1312" y="144" width="160" height="18" rx="4" fill="#ffffff" stroke="#c8e6c9"/>
  <text x="1392" y="157" font-size="10.5" font-weight="700" text-anchor="middle" fill="#2e7d32">Read-only SAS (HTTPS)</text>

  <!-- Legend & Footer (y=976..1026) -->
  <rect x="24" y="974" width="1472" height="50" rx="8" fill="#f8fafc" stroke="#cfd8dc" stroke-width="1"/>
  <line x1="46" y1="993" x2="82" y2="993" stroke="#1565c0" stroke-width="2.2" marker-end="url(#arr-blue)"/>
  <text x="90" y="997" font-size="11.5" fill="#263238">Public Web Traffic</text>

  <line x1="220" y1="993" x2="256" y2="993" stroke="#c62828" stroke-width="2.2" marker-end="url(#arr-red)"/>
  <text x="264" y="997" font-size="11.5" fill="#263238">Admin SSH (/32)</text>

  <line x1="385" y1="993" x2="421" y2="993" stroke="#6a1b9a" stroke-width="2.2" marker-end="url(#arr-purple)"/>
  <text x="429" y="997" font-size="11.5" fill="#263238">Managed Disk / Snapshot / LUN</text>

  <line x1="635" y1="993" x2="671" y2="993" stroke="#2e7d32" stroke-width="2.2" marker-end="url(#arr-green)"/>
  <text x="679" y="997" font-size="11.5" fill="#263238">Blob Upload / Read-Only SAS</text>

  <line x1="870" y1="993" x2="906" y2="993" stroke="#ef6c00" stroke-width="2.2" marker-end="url(#arr-orange)"/>
  <text x="914" y="997" font-size="11.5" fill="#263238">Managed Identity &amp; RBAC</text>

  <line x1="1095" y1="993" x2="1131" y2="993" stroke="#37474f" stroke-width="2" marker-end="url(#arr-gray)"/>
  <text x="1139" y="997" font-size="11.5" fill="#263238">Internal Docker Bridge</text>

  <text x="46" y="1015" font-size="10.5" font-style="italic" fill="#607d8b">Source: scripts/azure/draw_architecture.py → docs/azure-evidence/architecture-azure.svg + .png (2x render). Verified against docs/azure-evidence/step1–step6 &amp; inventory.txt.</text>
</svg>
"""

def main():
    SVG_OUT.parent.mkdir(parents=True, exist_ok=True)
    SVG_OUT.write_text(SVG, encoding="utf-8")

    html = (
        "<!DOCTYPE html><html><body style='margin:0;padding:0;background:#fff;'>"
        f"{SVG}"
        "</body></html>"
    )
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True, args=["--no-proxy-server"])
        ctx = b.new_context(viewport={"width": 1520, "height": 1040}, device_scale_factor=2)
        page = ctx.new_page()
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(400)
        page.screenshot(path=str(PNG_OUT))
        ctx.close()
        b.close()
    print(f"Wrote {SVG_OUT} ({SVG_OUT.stat().st_size} B) and {PNG_OUT} ({PNG_OUT.stat().st_size} B)")

if __name__ == "__main__":
    main()
