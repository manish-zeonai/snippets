#!/usr/bin/env python3
"""
Bulk-create RBAC users from an Excel sheet.

Reads users from an .xlsx, builds the POST payload per roleType rules,
calls the rbac/users endpoint, and writes the result back into the `status`
column (so reruns skip rows already marked "done").

Field rules by roleType:
  super_admin     -> adminRoles / nonAdminRoles / repositories left empty
  selective_admin -> all three filled
  non_admin       -> nonAdminRoles + repositories filled, adminRoles empty

Usage:
  pip install requests openpyxl
  python bulk_create_rbac_users.py users.xlsx --dry-run        # build + print, no POST
  export RBAC_API_TOKEN="ey..."                                # your bearer token
  python bulk_create_rbac_users.py users.xlsx                  # live run
"""

import os
import sys
import json
import time
import getpass
import argparse
import requests
from openpyxl import load_workbook

# --- Config -----------------------------------------------------------------

BASE_URL = "http://localhost:3000/api"
API_URL = f"{BASE_URL}/rbac/users"
LOGIN_URL = f"{BASE_URL}/login"
ROLES_URL = f"{BASE_URL}/rbac/roles"
TOKEN = os.environ.get("RBAC_API_TOKEN", "")  # export RBAC_API_TOKEN=...

# The sheet holds human labels ("DTO-role", "dept admin") but the API wants
# numeric IDs. Map every label that appears in the sheet to its ID(s).
# A single label may map to one OR several IDs.
# >>> FILL THESE IN <<<
ADMIN_ROLE_MAP = {
    "dept admin": [],     # e.g. [592, 581]
    "super admin": [],    # super_admin sends no adminRoles anyway
}
NONADMIN_ROLE_MAP = {
    "DTO-role": [],       # e.g. [768]
    "EA-role": [],
    "AO-role": [],
    "CS-role": [],
}

# Repositories are NOT in the sheet. Define how they get assigned to every
# selective_admin / non_admin user. Simplest model: same repo list + roleId
# for everyone. Replace build_repositories() if you need per-user logic.
# >>> FILL THESE IN <<<
REPO_IDS = [
    # "5576843e-d2e8-4888-aa96-9777922afe6e",
    # "d6e2bcf1-cf4d-4e38-97bf-012331a28849",
]
DEFAULT_REPO_ROLE_ID = "709"   # API expects roleId as a string here

# When True, super_admin / non_admin omit the empty keys entirely instead of
# sending empty arrays. Flip to taste / API requirement.
OMIT_EMPTY_KEYS = False

# Column headers exactly as they appear in row 1 of the sheet.
COL = {
    "firstName": "firstName",
    "lastName": "lastName",
    "email": "email",
    "designation": "designation",
    "roleType": "roleType",
    "adminRoles": "adminRoles",
    "nonAdminRoles": "nonAdminRoles",
    "repositories": "repositories",
    "status": "status",
}

# --- Helpers ----------------------------------------------------------------

def parse_labels(cell):
    """Split a cell into a list of labels (comma / newline separated)."""
    if cell is None:
        return []
    return [p.strip() for p in str(cell).replace("\n", ",").split(",") if p.strip()]

def map_roles(labels, table):
    ids, unknown = [], []
    for label in labels:
        if label in table:
            ids.extend(table[label])
        else:
            unknown.append(label)
    return ids, unknown

def build_repositories(role_type, repo_cell=None):
    """Repositories come from the sheet's `repositories` column, one entry per
    comma/newline-separated token. A token is either:
        <repositoryId>                 -> uses DEFAULT_REPO_ROLE_ID
        <repositoryId>:<roleId>        -> explicit per-repo role
    If the cell is empty, fall back to the global REPO_IDS (if any)."""
    entries = []
    for tok in parse_labels(repo_cell):
        if ":" in tok:
            rid, role = tok.split(":", 1)
            entries.append({"repositoryId": rid.strip(), "roleId": role.strip()})
        else:
            entries.append({"repositoryId": tok, "roleId": DEFAULT_REPO_ROLE_ID})
    if entries:
        return entries
    if REPO_IDS:
        return [{"repositoryId": rid, "roleId": DEFAULT_REPO_ROLE_ID} for rid in REPO_IDS]
    return []

def build_payload(row):
    role_type = (row["roleType"] or "").strip()
    payload = {
        "firstName": row["firstName"],
        "lastName": row["lastName"],
        "email": row["email"],
        "designation": row["designation"],
        "roleType": role_type,
        "adminRoles": [],
        "nonAdminRoles": [],
        "repositories": [],
    }
    warnings = []

    if role_type == "super_admin":
        pass  # all three stay empty
    elif role_type == "selective_admin":
        a, ua = map_roles(parse_labels(row["adminRoles"]), ADMIN_ROLE_MAP)
        n, un = map_roles(parse_labels(row["nonAdminRoles"]), NONADMIN_ROLE_MAP)
        payload["adminRoles"] = a
        payload["nonAdminRoles"] = n
        payload["repositories"] = build_repositories(role_type, row["repositories"])
        warnings += [f"unknown adminRole label '{x}'" for x in ua]
        warnings += [f"unknown nonAdminRole label '{x}'" for x in un]
    elif role_type == "non_admin":
        n, un = map_roles(parse_labels(row["nonAdminRoles"]), NONADMIN_ROLE_MAP)
        payload["nonAdminRoles"] = n
        payload["repositories"] = build_repositories(role_type, row["repositories"])
        warnings += [f"unknown nonAdminRole label '{x}'" for x in un]
    else:
        warnings.append(f"unrecognized roleType '{role_type}'")

    if OMIT_EMPTY_KEYS:
        payload = {k: v for k, v in payload.items() if v != []}
    return payload, warnings

def get_token(username, password):
    """Log in and return the bearer token from data.token."""
    resp = requests.post(LOGIN_URL, json={"username": username, "password": password}, timeout=30)
    if not resp.ok:
        sys.exit(f"Login failed [{resp.status_code}]: {resp.text[:300]}")
    try:
        token = resp.json()["data"]["token"]
    except (ValueError, KeyError, TypeError):
        sys.exit(f"Login response had no data.token: {resp.text[:300]}")
    if not token:
        sys.exit("Login succeeded but token was empty")
    return token

def fetch_roles(token):
    """GET /rbac/roles -> list of role dicts."""
    headers = {"Authorization": f"Bearer {token}"}
    resp = requests.get(ROLES_URL, headers=headers, timeout=30)
    if not resp.ok:
        sys.exit(f"Fetching roles failed [{resp.status_code}]: {resp.text[:300]}")
    return resp.json().get("data", [])

def resolve_role_maps(token):
    """Fill any empty entries in ADMIN_ROLE_MAP / NONADMIN_ROLE_MAP by matching
    the sheet label against roleName from /rbac/roles. admin labels match
    roleType 'admin'; non-admin labels match roleType 'non-admin'."""
    roles = fetch_roles(token)
    admin_by_name = {r["roleName"]: r["roleId"] for r in roles if r.get("roleType") == "admin"}
    nonadmin_by_name = {r["roleName"]: r["roleId"] for r in roles if r.get("roleType") == "non-admin"}
    unresolved = []
    for label, ids in ADMIN_ROLE_MAP.items():
        if not ids and label in admin_by_name:
            ADMIN_ROLE_MAP[label] = [admin_by_name[label]]
    for label, ids in NONADMIN_ROLE_MAP.items():
        if not ids and label in nonadmin_by_name:
            NONADMIN_ROLE_MAP[label] = [nonadmin_by_name[label]]
    # Report what we ended up with (super admin legitimately stays empty).
    print("resolved role IDs:")
    for label, ids in {**ADMIN_ROLE_MAP, **NONADMIN_ROLE_MAP}.items():
        print(f"  {label!r:18} -> {ids}")
        if not ids and label != "super admin":
            unresolved.append(label)
    if unresolved:
        print(f"WARNING: no roleId found for: {unresolved}")
    return unresolved

def post_user(payload):
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    return requests.post(API_URL, headers=headers, json=payload, timeout=30)

# --- Main -------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", help="path to the users .xlsx")
    ap.add_argument("--sheet", default=None, help="sheet name (default: active)")
    ap.add_argument("--dry-run", action="store_true", help="build + print payloads, do not POST")
    ap.add_argument("--username", default=None, help="login email; fetches a token via the login endpoint")
    ap.add_argument("--password", default=None, help="login password (omit to be prompted securely)")
    ap.add_argument("--auto-roles", action="store_true", help="fetch /rbac/roles and resolve role IDs by name")
    args = ap.parse_args()

    global TOKEN
    if args.username:
        password = args.password or os.environ.get("RBAC_PASSWORD") or getpass.getpass(f"Password for {args.username}: ")
        TOKEN = get_token(args.username, password)
        print(f"logged in as {args.username} — token acquired")
    elif not args.dry_run and not TOKEN:
        sys.exit("Provide --username (to log in) or set RBAC_API_TOKEN, or use --dry-run")

    if args.auto_roles:
        if not TOKEN:
            sys.exit("--auto-roles needs a token; pass --username to log in first")
        resolve_role_maps(TOKEN)

    wb = load_workbook(args.xlsx)
    ws = wb[args.sheet] if args.sheet else wb.active

    headers = {c.value: c.column for c in ws[1] if c.value}
    required = [COL["firstName"], COL["email"], COL["roleType"], COL["status"]]
    missing = [h for h in required if h not in headers]
    if missing:
        sys.exit(f"Sheet is missing columns: {missing}")

    def cell(r, key):
        col = headers.get(COL[key])
        return ws.cell(row=r, column=col).value if col else None

    status_col = headers[COL["status"]]
    posted = skipped = failed = 0

    for r in range(2, ws.max_row + 1):
        email = cell(r, "email")
        if not email:
            continue
        status = (str(cell(r, "status") or "")).strip().lower()
        if status != "pending":
            # only create users explicitly marked "pending"
            skipped += 1
            continue

        row = {k: cell(r, k) for k in COL}
        payload, warnings = build_payload(row)
        for w in warnings:
            print(f"  row {r} ({email}): WARN {w}")

        if args.dry_run:
            print(f"row {r} ({email}):")
            print(json.dumps(payload, indent=2))
            continue

        try:
            resp = post_user(payload)
            if resp.ok:
                ws.cell(row=r, column=status_col).value = "done"
                posted += 1
                print(f"row {r} ({email}): done [{resp.status_code}]")
            else:
                ws.cell(row=r, column=status_col).value = f"failed {resp.status_code}"
                failed += 1
                print(f"row {r} ({email}): FAILED {resp.status_code} {resp.text[:200]}")
        except requests.RequestException as e:
            ws.cell(row=r, column=status_col).value = "failed"
            failed += 1
            print(f"row {r} ({email}): ERROR {e}")

        wb.save(args.xlsx)   # save after each row so progress survives interruption
        time.sleep(0.2)

    if args.dry_run:
        print("\ndry run complete — nothing posted")
    else:
        print(f"\nposted={posted} skipped={skipped} failed={failed}")

if __name__ == "__main__":
    main()


