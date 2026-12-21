"""Read the mixed historical OakLingo register without changing its Markdown."""

from __future__ import annotations

import hashlib
import re
from datetime import date

# arch:deterministic — Markdown boundaries and explicit rule labels in the register.
_HEADING = re.compile(r"^(#{1,3})[ \t]+([^\r\n]+)", re.MULTILINE)
_DATE = re.compile(r"\b\d{4}-\d\d-\d\d\b")
_RULE = re.compile(r"^\*\*(?:the )?rule(?: adopted)?[.:]\*\*[ \t]*", re.IGNORECASE | re.MULTILINE)


def fingerprint(title: str, note: str) -> str:
    return hashlib.sha256((title + "\n" + note).encode()).hexdigest()


def sections(text: str, limit: int) -> list[tuple[str, str, str]]:
    """Emit dated notes. Only a second-level heading can introduce an empty group."""
    text = text.replace("\r\n", "\n")
    heads = _HEADING.finditer(text)
    header = next(heads, None)
    if not header or header[0].strip() != "# Lessons learned":
        return []
    current = next(heads, None)
    parent = ""
    rows = []
    seen = set()
    while current and len(rows) < limit:
        following = next(heads, None)
        level = len(current[1])
        title = current[2].strip()
        body = text[current.end() : following.start() if following else len(text)].strip()
        match = _DATE.search(title)
        day = match[0] if match else (parent if level == 3 else "")
        try:
            date.fromisoformat(day)
        except ValueError:
            return []
        if level != 3:
            parent = day
        if not title or len(title) > 160 or len(body) > 20_000 or "\ufffd" in title + body:
            return []
        if not body:
            if level != 2 or not following or len(following[1]) != 3:
                return []
        else:
            key = fingerprint(title, body)
            if key in REVIEWED:
                day, title, instruction = REVIEWED[key]
            else:
                pieces = _RULE.split(body, maxsplit=2)
                instruction = pieces[1].strip() if len(pieces) == 2 and pieces[1].strip() else body
            identity = (day, title, instruction)
            if identity not in seen:
                rows.append(identity)
                seen.add(identity)
        current = following
    return rows


# Reviewed exact source fingerprints. A change to a member requires fresh review.
# Each group supplies one dated title and instruction. No fuzzy merges at runtime.
_GROUPS = (
    (
        (
            "4e30fccfd8ed8fb294dbba40bbcb634c68ccaeec0fa57afc931199e9f9d91a9d",
            "95f46b6fdaec8943c7eb695779fe0d8a69790029af0698ac388f806b2115e4d0",
            "190df500077c38db5d4400cd79f930ef93d29dd8a9f3a85e3f89cc443ac0b915",
            "68f82663dc1ec719beb0a2d9e12f83c67b7547b1f6c950476422ec7e500db085",
            "d5690e2b616a238a949fe43ea6ba7aff78242566eea8316d3e836f4c52bdd87b",
        ),
        (
            "2026-11-28",
            "Scope backlog changes to the current task",
            (
                "Fetch the latest main and inspect the backlog report before making changes. Use --only with the current "
                "task IDs. Verify every affected issue and board status against its source file. Reconcile any unrelated "
                "change with its owner."
            ),
        ),
    ),
    (
        (
            "35a0a5b6fba70ba1020aaec6a18cd0ccf0b122f0de484b7bd3544753b0e08ff3",
            "7a172983d22cab879dcbbf6569fc6c730d484286c70841266418f9a898301020",
            "9bb82c365fdd789fbb8fddb0e42299fa3556fc32dda583e5091b90741e0b9a01",
        ),
        (
            "2026-11-28",
            "Verify the issue link after creating a backlog item",
            (
                "Read the item back after sync. Confirm the GitHub link is on its own line after the entire Status field, "
                "including wrapped lines. Run the backlog validator."
            ),
        ),
    ),
    (
        (
            "69a6688127c0d42d9d46fa006607e46f896959e60dc469d0a83b8af734d99454",
            "6c2cfe8906a9f1b878c36714327f3490f2d17fa20b505b5c44d814f923003d77",
            "fc5ed66e1ddca9b9782c1ed9b848b8a36e0fa78a8616beb4f0722411f0934636",
            "dcf00855854b579d7870a9b1108310352d274ff73ce0d88570325a4f39045346",
        ),
        (
            "2026-12-13",
            "Review translation script changes before staging",
            (
                "Inspect per-language diffs and counts under messages after translation, including --redo runs. Separate "
                "intended additions from unrelated reordering and line ending changes. Stage only reviewed changes and "
                "preserve parallel work."
            ),
        ),
    ),
    (
        (
            "3ce9b3d30411822af37925cf5b5654f9709db906c69be069acdc8d7fbbf9a8a2",
            "526a25a877b4d5af5b2b04a18811283791d6f69e6b43826b042274a82cc4439f",
        ),
        (
            "2026-11-29",
            "Preserve escape sequences when editing regular expressions",
            (
                "Use a literal editor or read the expression from a file instead of passing it through nested string "
                "substitutions. Inspect the final pattern and test both matching and nonmatching inputs."
            ),
        ),
    ),
    (
        (
            "409b21aa5c7d17dbc988ac807806faface0c7fd2117594b05103e2249b6c1b81",
            "b484b19e9e05707a9ab60d4463cbac7492c5be94340acfc14ed225daf334a747",
            "6d71752b2456bb2a2aa66b02e3d1b141368afa1fdc0bb24354ebd5d194ad5496",
            "ecc1a233518e852135821a599e40ea0db1e0abdcf2c2a3e3fbfdc073d88e3c2e",
            "92a7576fa2ec189ee559ef0f3f7565f6fba906fb8fd7cf9a8d7100175ed884e0",
            "00ed8c9578d138f4042c2f2e05f2639b1b765175643d7d8e1ff721610336377c",
        ),
        (
            "2026-12-09",
            "Keep scripted edits intact through shell quoting",
            (
                "Write the script as a file with literal text, run it from the intended worktree and inspect the diff for "
                "altered backslashes, quoting, unexpected control characters and encoding changes. Run the relevant type "
                "checks or tests."
            ),
        ),
    ),
    (
        (
            "3d615327cbdffee39e78345dc2140d9c25c051acc8346082ca4dad451e8d638d",
            "cccd07d0bef42ef6edeb691a31e5b32583bf5307123470f99143ad0a5d0d888c",
            "d4b678b23eaaf39e01ffe5b0019c946ef1a12f9ea6f6a2b655253164a974a4e3",
            "04f70ede3ef04d06f92bcad81f73eec64ebcaca6ffeedc23380337ddcb3a608e",
        ),
        (
            "2026-12-12",
            "Check dependency resolution before starting a worktree server",
            (
                "Prefer a separate dependency install. Verify the worktree root, private build output and free port. For "
                "an existing linked installation incompatible with Turbopack, test the webpack development server with "
                "its working directory set explicitly."
            ),
        ),
    ),
    (
        (
            "4e66c83adf412d24ff8b54b421b1bffe5b47c07197cc7ae32b05212cd9dcec16",
            "b967160ee4cde0d5e9b7f682987fe9e85c9f45a7060ea3a198721dab88bd550c",
            "47569dadbcba1c8cf16a7c0163c2c62c6ec287b64b01b0c35df229317ef845b8",
            "2d5cca27560f09690b260307d0d873b886dd690418ffdc39a2b9a14241d80904",
            "cdb7bc1f12125f72891c5303f223c6e47364eabcee77174297c761aa4456a859",
        ),
        (
            "2026-11-21",
            "Protect the primary installation from worktree and build cleanup",
            (
                "Use an independent install for builds. Inspect junctions and links in both the checkout and generated "
                "build directories before any authorized cleanup. Do not descend into shared targets. Verify packages in "
                "the original checkout afterwards."
            ),
        ),
    ),
    (
        (
            "c14ce3beb3582d3a8fab311e159855c1ef4f37d3ab9f763373f4efa1348204f2",
            "435a91b55af3699f0b3e46d3e96b5a6e1372ca7bc8cf50b453ba930399f5bbee",
        ),
        (
            "2026-12-14",
            "Verify the database project link in each worktree",
            (
                "Check the intended project identity and local Supabase CLI link metadata in the current worktree before "
                "a migration. Check missing or stale local metadata before treating a connection error as a network "
                "outage. Keep credentials out of Git."
            ),
        ),
    ),
    (
        (
            "5983a3fa6df22de3cfe665df4891dd2db9a1fc9682f4fc1ccee590a6b92ab3f0",
            "affc37971bc0d94811405627b5f950e3ac1cd02cae869006f81e4364c191dc1c",
        ),
        (
            "2026-12-05",
            "Restrict server action module exports",
            (
                "Export only asynchronous server functions at runtime from a use server module. Keep shared constants and "
                "types in a separate module. Verify the export test and a production build."
            ),
        ),
    ),
    (
        (
            "3d6a814f3b01daa2e55aa0a19025ea8cdb5c3de4c88d72e97b461d4919726542",
            "931fc49ba3d4db49e3d19df264266221869b7741adcd116f8fc3bc82e2fb4888",
        ),
        (
            "2026-11-18",
            "Start preview servers from the intended checkout",
            (
                "Check which launch configuration the preview tool actually reads. Use an explicit worktree directory and "
                "a dedicated port, verify the revision served and leave the primary server and unrelated configuration "
                "intact."
            ),
        ),
    ),
    (
        (
            "702869630c1527b98731a55ed5769fdb0db503518ee430bd24a0b7b4c24b6dcc",
            "e07dab2e03f453d7c463bc494a46670f43626aa638b86df13c5957e15bc0fc06",
        ),
        (
            "2026-12-12",
            "Verify the worktree has its own Next.js installation",
            (
                "Check the local Next.js package and lockfile before starting a worktree server. Ensure the executable "
                "resolves in that checkout and verify the working directory. Do not rely on a parent installation."
            ),
        ),
    ),
    (
        ("6c043db54d1e864cacda9c0edb984e076b42f678452732f3eca658b35a352e0d",),
        (
            "2026-12-14",
            "Recover a damaged Git configuration from verified repository settings",
            (
                "Keep a backup, verify the remote and branch settings independently, and compare the recovered checkout "
                "with the expected revision before resuming."
            ),
        ),
    ),
    (
        ("870fa04b3f2570ed7c94d8e40352f1a943a2cfa61f2a1a28be47343d1e3f70df",),
        (
            "2026-12-12",
            "Check localhost binding and trusted proxy behavior",
            (
                "Use localhost for the development server and inspect startup logs for silent errors. Verify "
                "forwarded-header trust separately on the actual hosting stack."
            ),
        ),
    ),
    (
        ("565a0d1cca62496bc2c4830c61127184ad290267a0d0202571b335f48cf2eb29",),
        (
            "2026-12-09",
            "Test a local production build in WebKit",
            (
                "Use a test-only request route for local protocol differences. Preserve production headers and verify "
                "that styles and application scripts load."
            ),
        ),
    ),
    (
        ("39b6d69540594819cbfab5ddd989360d795d709575dd68bf3754eb98de08e11d",),
        (
            "2026-11-18",
            "Verify database capacity before bulk writes",
            (
                "Check used and provisioned capacity and auto-expansion for the intended database. Allow for transaction "
                "logs and verify headroom before starting."
            ),
        ),
    ),
    (
        ("d8160a30f444450d998fd95a4721cd96eba771a8d7923f01387e7bd8a20d8477",),
        (
            "2026-11-16",
            "Keep worktrees inside the repository",
            (
                "Use the ignored worktree directory and keep it outside lint and typecheck scans. Keep temporary output "
                "in the scratch directory."
            ),
        ),
    ),
    (
        ("6f3d33ecf6933990ad8f429fec896b7850acae20c8387cac86dfa3078aa3a74b",),
        (
            "2026-11-13",
            "Protect parallel worktrees from automatic cleanup",
            (
                "Keep worktrees under the repository’s designated directory and preserve parallel changes. Verify "
                "ownership and recovery references before any authorized cleanup."
            ),
        ),
    ),
    (
        ("5d7583ee7ae1dd188e7cc384976fe4b990de12f621e46d77275051dd44cdb51e",),
        (
            "2026-10-05",
            "Date rebuilt progress without repeating past announcements",
            (
                "Mark past derived achievements as seen using their historical dates where known. Test that a rebuild "
                "announces only genuinely new progress."
            ),
        ),
    ),
    (
        ("a22ed76166eb17e56be9ce6babaa2f20c123e76beba233242c83a3696e91e917",),
        (
            "2026-09-18",
            "Check development instance state before changing onboarding",
            (
                "Verify the intended development instance with its own tools and account inventory. Check the actual "
                "application behavior before changing provider configuration."
            ),
        ),
    ),
    (
        ("61991a42cde4b030fff6ac037137911b725697bc198ca5792e8ef1bf7e812888",),
        (
            "2026-09-11",
            "Verify language-specific state after a remount fix",
            (
                "Test the language switch, settings form, dictionary pair and import defaults together. Reset only "
                "language-specific state and keep the reader mounted."
            ),
        ),
    ),
    (
        ("1cdfec0d0040e87d6511b2daef7d47544a8160439276655ca2e5d0f60c68afcc",),
        (
            "2026-11-13",
            "Verify dependencies match the worktree revision",
            (
                "Compare the checkout lockfile and installed packages before diagnosing type errors. An older shared "
                "install can lack packages required by the current revision."
            ),
        ),
    ),
    (
        ("328b7ef3273a4f688b26db9a87ad6461a9c80f60b8e8c5298cff61673f909c3f",),
        (
            "2026-11-21",
            "Distinguish a rate-limited dictionary lookup from an empty response",
            (
                "Check provider response status using the application’s actual client. Test rate limits and recovery "
                "separately from legitimate missing results."
            ),
        ),
    ),
    (
        ("0c49edd659f2bc9fa483de5ca44a62fb703d38eb849b8446f18aa6ba984652ef",),
        (
            "2026-11-15",
            "Verify the actual placement of social advertisements",
            (
                "Check campaign placement and the public profile separately. A paid impression alone cannot establish "
                "that an organic post exists."
            ),
        ),
    ),
)
REVIEWED = {k: row for keys, row in _GROUPS for k in keys}
