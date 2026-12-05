#!/usr/bin/env python3
"""Draw the Azure bonus architecture diagram (PNG + editable source).

Run: python scripts/azure/draw_architecture.py
Output: docs/azure-evidence/architecture-azure.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path("docs/azure-evidence/architecture-azure.png")

C_RG = "#e8f0fe"
C_VNET = "#d2e3fc"
C_PUB = "#ceead6"
C_PRIV = "#fce8e6"
C_VM = "#fef7e0"
C_STG = "#e6f4ea"
C_DISK = "#f3e8fd"
C_IAM = "#fff1e0"
C_NSG = "#f1f3f4"
EDGE = "#5f6368"

fig, ax = plt.subplots(figsize=(16, 12), dpi=150)
ax.set_xlim(0, 100)
ax.set_ylim(0, 86)
ax.axis("off")


def box(x, y, w, h, title, lines=(), fc="#ffffff", ec=EDGE, lw=1.2, ts=10, ls=8.2, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.6",
                                linewidth=lw, edgecolor=ec, facecolor=fc, zorder=2,
                                linestyle="--" if dashed else "-"))
    ax.text(x + w / 2, y + h - 0.9, title, ha="center", va="top", fontsize=ts,
            fontweight="bold", color="#202124", zorder=3)
    ty = y + h - 2.3
    for line in lines:
        ax.text(x + 0.6, ty, line, ha="left", va="top", fontsize=ls, color="#3c4043", zorder=3)
        ty -= 1.28


def arrow(x1, y1, x2, y2, text="", color="#1a73e8", rad=0.0, fs=7.6, lw=1.5):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12,
                                 linewidth=lw, color=color, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.4, text, ha="center", va="bottom",
                fontsize=fs, color=color, zorder=3,
                bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))


def elbow(points, text="", color="#188038", fs=7.6):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    ax.plot(xs[:-1] + [xs[-1]], ys[:-1] + [ys[-1]], color=color, lw=1.5, zorder=1)
    ax.annotate("", xy=points[-1], xytext=points[-2],
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5), zorder=1)
    if text:
        ax.text(points[0][0] + 0.8, points[0][1] + 0.5, text, fontsize=fs, color=color,
                zorder=3, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))


# Users / internet (outside the resource group)
box(38, 78, 24, 5, "Browser (HTTPS) + SSH admin", ["admin source /32 only for :22"],
    fc="#ffffff", ec="#202124", ts=9, ls=8)

# Resource group
box(1, 1, 98, 75, "", fc=C_RG, ec="#1967d2", lw=2.0)
ax.text(3, 74.0, "rg-pubg-oracle-azure   (project=cse363-bonus, owner=student)",
        fontsize=10.5, fontweight="bold", color="#1967d2", zorder=3)

# VNet
box(3, 28, 61, 44, "", fc=C_VNET, ec="#1967d2", lw=1.6)
ax.text(4.2, 70.6, "VNet vnet-pubg  10.20.0.0/16", fontsize=11, fontweight="bold",
        color="#1967d2", zorder=3)

# Public subnet
box(24, 31, 38, 39, "snet-public  10.20.1.0/24", fc=C_PUB, ec="#188038", lw=1.4, ts=9.5)
box(26, 63.5, 34, 5.2, "pip-pubg-oracle  Standard static IP + DNS label",
    ["pubg-oracle-az.<region>.cloudapp.azure.com"], fc="#ffffff", ec="#f29900", ts=8, ls=7.4)
box(26, 38, 34, 24, "vm-pubg-oracle  Ubuntu 24.04 LTS", [
    "Docker Compose, internal network only:",
    "caddy :80/:443 -> api :8000 -> db :5432",
    "caddy /mcp -> mcp :8001 (Bearer required)",
    "db is never published; bot/scheduler off",
    "",
    "OS disk osdisk-vm-pubg-oracle 30 GiB SSD",
    "Data disk disk-pubg-data 4 GiB -> /data",
    "PostgreSQL data: /data/postgres (999:700)",
], fc=C_VM, ec="#f29900", lw=1.6, ts=9, ls=7.7)
box(26, 31.6, 34, 5.2, "nsg-public (subnet + NIC, stateful)", [
    "100/110 allow 80,443 from Internet; 120 allow 22 from admin/32; 4000 deny rest",
], fc=C_NSG, ec="#d93025", ts=8, ls=7.2)

# Private subnet
box(5, 31, 17, 39, "snet-private  10.20.2.0/24", fc=C_PRIV, ec="#d93025", lw=1.4, ts=9)
box(6.2, 38, 14.6, 27, "nsg-private", [
    "100 allow 5432 from",
    "    10.20.1.0/24 only",
    "200 deny Internet",
    "default deny inbound",
    "",
    "no public IP",
    "no Internet route",
    "reserved: DB tier",
], fc=C_NSG, ec="#d93025", ts=8.4, ls=7.2)
ax.text(13.5, 33.2, "DB runs in the public-subnet\ncontainer to avoid a second VM cost",
        ha="center", va="top", fontsize=7, color="#5f6368", zorder=3)

# Storage account (right column)
box(68, 55, 30, 19.5, "Storage Account  stpubgoraclebonus****", [
    "StorageV2 / Standard_LRS / TLS 1.2",
    "HTTPS only; public blob access disabled",
    "container backups (private)",
    "objects: test.txt + pg_dump .dump",
    "write/read via VM managed identity",
    "SAS: read-only, one blob, 1 hour",
], fc=C_STG, ec="#188038", ts=9, ls=7.8)
box(68, 40, 30, 12, "Managed identity + RBAC", [
    "VM system-assigned identity",
    "role: Storage Blob Data Contributor",
    "scope: storage account",
    "container scope rejected by API",
    "az login --identity on the VM",
    "outside scope -> AuthorizationFailed",
], fc=C_IAM, ec="#e37400", ts=9, ls=7.6)
box(68, 25, 30, 12, "SAS client (external)", [
    "GET with SAS -> 200",
    "GET without SAS -> 409",
    "PUT with read-only SAS -> 403",
    "expired SAS -> 403",
], fc="#ffffff", ec="#188038", ts=9, ls=7.8)
arrow(83, 52, 83, 54.8, "", color="#e37400", fs=7)
elbow([(68, 58), (66.5, 58), (66.5, 31), (68, 31)], "", color="#188038")
ax.text(67.0, 44, "SAS", rotation=90, ha="center", va="center", fontsize=7.2, color="#188038", zorder=3)

# Disks below the VNet
box(5, 6, 14, 18, "disk-pubg-data", [
    "4 GiB StandardSSD_LRS",
    "LUN 0, ext4 by UUID",
    "/etc/fstab nofail",
    "mounted at /data",
], fc=C_DISK, ec="#9334e6", ts=8.6, ls=7.6)
box(22, 6, 14, 18, "snap-pubg-data-*", [
    "snapshot of data disk",
    "Standard_LRS",
    "db stopped (consistent)",
    "time measured in step4",
], fc=C_DISK, ec="#9334e6", ts=8.6, ls=7.6)
box(39, 6, 14, 18, "disk-pubg-restore", [
    "created from snapshot",
    "attached LUN 1",
    "mounted at /restore",
    "marker + sha256 compared",
], fc=C_DISK, ec="#9334e6", ts=8.6, ls=7.6)
elbow([(60, 39), (63, 39), (63, 27), (12, 27), (12, 24.2)], "", color="#9334e6")
ax.text(48, 27.7, "attach / mount", ha="center", fontsize=7.2, color="#9334e6", zorder=3)
arrow(19.2, 15, 21.8, 15, "", color="#9334e6", fs=7)
arrow(36.2, 15, 38.8, 15, "", color="#9334e6", fs=7)

# Network / admin arrows
arrow(50, 78, 50, 69.0, "", color="#188038")
arrow(50, 63.4, 50, 62.2, "", color="#188038")
arrow(60, 57, 68, 57, "", color="#188038", fs=7.2)
ax.text(64, 58.0, "blob", ha="center", fontsize=7.2, color="#188038", zorder=3)

ax.text(3, 3.4, "Blue: network. Green: storage/SAS. Purple: managed disk/recovery. Orange: identity. "
                "Only caddy publishes ports; 5432/8000/8001 are never published.",
        fontsize=8, color="#3c4043")
ax.text(3, 1.9, "Source: scripts/azure/draw_architecture.py. Names and values match docs/azure-evidence/PLAN.md "
                "and the real command output in step1-step6.",
        fontsize=7.4, color="#80868b", style="italic")

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print(f"wrote {OUT}")
