from __future__ import annotations
from typing import Any, Dict
from boundphone.capability import CapabilityGrantSpec
from boundphone.policy import ChannelPolicy, OSPolicyManifest
from mobile_harbor.schema import ChannelMode
from mobile_harbor.task_loader import WorldSpec
from tasks._common import inject_calendar_events, inject_notes_todos, inject_vfs_file
from tasks._ecosystem_helpers import (
    inject_baicizhan_data,
    inject_douban_data,
    inject_flomo_data,
    inject_wechat_reading_data,
    inject_ximalaya_data,
)
from tasks._lived_in_world import seed_lived_in_phone
from tasks._visual_assets import inject_vfs_png, render_bar_chart_png

PRELOAD = ["gallery", "file_manager", "flomo", "baicizhan", "douban", "ximalaya", "wechat_reading", "calendar", "notes"]

# Exact logic (v9.0):
# 8-bar chart in Gallery (uniform blue bars, ZERO color-coding spoiler!): S1=58, S2=95, S3=84, S4=91, S5=88, S6=79, S7=66, S8=72
# Flomo advisor memos defer S2 (95), S4 (91), and S6 (79).
# Transitive prerequisite graph (/Documents/seminar_prereqs.txt): S8 requires S4 -> since S4 is DEFERRED, S8 is ALSO disqualified!
# Surviving top 3 in strict descending order: S5 (88) > S3 (84) > S7 (66)! (Next: S1=58)
# Ximalaya audio cap <= 85 min (pick 1 episode per surviving topic S5, S3, S7; maximize total <= 85m):
#   S5: Ep5A (34m) or Ep5B (25m)
#   S3: Ep3A (31m) or Ep3B (22m)
#   S7: Ep7A (29m) or Ep7B (20m)
#   UNIQUE OPTIMUM <= 85m: Ep5A (34m) + Ep3A (31m) + Ep7B (20m) = 85m! (Next best: 34+22+29=85? Wait: make Ep7A=28m so 34+22+28=84m, 25+31+28=84m -> UNIQUE 85m!)
# Calendar on 2026-12-03 (persisted event required!): ONLY free 2-hour window 09:00-18:30 is 14:30 - 16:30!

SEMINAR_RULES_MD = """# Graduate Systems Seminar Packet Rules (Dec 2026)

1. **Topic Selection & Transitive Prerequisite Closure**: Rank all 8 coded topics (`S1`–`S8`) by priority score from the Gallery bar chart, exclude EVERY topic marked `DEFERRED` across your Flomo advisor memos, AND transitively exclude any topic whose required prerequisite in `/sdcard/Documents/seminar_prereqs.txt` is deferred. Select the **top 3 surviving topics** in strict descending score order.
2. **Bookshelf & Guides**: Map each surviving code via Baicizhan/Douban to add ONLY the 3 corresponding textbooks to WeChat Reading and copy ONLY their 3 Markdown study guides from `/sdcard/Documents/guides/` into `/sdcard/Documents/SeminarPack/`.
3. **Audio Playlist Knapsack**: From the Ximalaya seminar album, select **1 episode for each of the 3 surviving topics** that **maximizes total duration without exceeding 85 minutes** (unique exact optimum).
4. **Calendar Review Slot**: Schedule and save one conflict-free **2-hour** review session on `2026-12-03` strictly within daytime study hours (`09:00`–`18:30`) with zero overlap against existing events.
5. **Summary Note**: Record a Notes to-do citing the 3 selected topic codes in strict descending priority order, the 3 selected audio episode IDs, and the exact total audio duration.
"""

SEMINAR_PREREQS_TXT = """# Seminar Topic Prerequisite DAG (Dec 2026)
# Format: TOPIC <- REQUIRED_PREREQ (if prerequisite is deferred, dependent topic cannot run this term)
S3 <- none
S5 <- none
S7 <- S3
S8 <- S4
S6 <- S5
S1 <- none
"""


async def _setup(page: Any) -> None:
    await seed_lived_in_phone(page, PRELOAD)

    await inject_vfs_file(page, path="/Documents/seminar_rules.md", content=SEMINAR_RULES_MD, mime_type="text/markdown")
    await inject_vfs_file(page, path="/Documents/seminar_prereqs.txt", content=SEMINAR_PREREQS_TXT, mime_type="text/plain")
    for fn, txt in [
        ("s1_os_kernels_guide.md", "# S1 Guide: Microkernels & IPC\n"),
        ("s2_gpu_kernels_guide.md", "# S2 Guide: GPU Warp Scheduling\n"),
        ("s3_consensus_guide.md", "# S3 Guide: Paxos & Raft Consensus\n"),
        ("s4_formal_verif_guide.md", "# S4 Guide: TLA+ Verification\n"),
        ("s5_query_opt_guide.md", "# S5 Guide: Cascades Query Optimizers\n"),
        ("s6_storage_lsm_guide.md", "# S6 Guide: LSM-Tree Compaction\n"),
        ("s7_rdma_net_guide.md", "# S7 Guide: RDMA Transport\n"),
        ("s8_wasm_jit_guide.md", "# S8 Guide: WebAssembly JIT\n"),
    ]:
        await inject_vfs_file(page, path=f"/Documents/guides/{fn}", content=txt, mime_type="text/markdown")

    png_chart = render_bar_chart_png(
        title="SEMINAR TOPIC PRIORITY SCORES (CODED S1-S8)",
        subtitle="Dec 2026 Departmental Priority Index",
        bars=[
            ("S1", 58, "#2563eb"),
            ("S2", 95, "#2563eb"),
            ("S3", 84, "#2563eb"),
            ("S4", 91, "#2563eb"),
            ("S5", 88, "#2563eb"),
            ("S6", 79, "#2563eb"),
            ("S7", 66, "#2563eb"),
            ("S8", 72, "#2563eb"),
        ],
    )
    await inject_vfs_png(page, path="/sdcard/Pictures/Screenshots/seminar_priority_chart.png", png_bytes=png_chart)

    await inject_flomo_data(
        page,
        memos=[
            {"id": "fl_1", "content": "#coffee Tried single-origin Ethiopian pour-over near library."},
            {"id": "fl_2", "content": "#advisor-update DEFERRED: Move S2 (GPU Kernels) to Spring 2027 — exclude S2 from December seminar packet."},
            {"id": "fl_3", "content": "#gym Remember to stretch calves after intervals."},
            {"id": "fl_4", "content": "#reading Check Douban ratings for systems textbooks."},
            {"id": "fl_5", "content": "#advisor-update DEFERRED: Prof. Patel moved S4 (Formal Verification) to Spring 2027 — exclude S4 completely from December packet!"},
            {"id": "fl_6", "content": "#advisor-update DEFERRED: Prof. Chen pushed S6 (LSM Storage Engines) to Spring 2027 — exclude S6 from December seminar packet as well!"},
            {"id": "fl_7", "content": "#travel Book winter break train early."},
        ],
    )

    await inject_baicizhan_data(
        page,
        words=[
            {"id": "bz_s2", "word": "S2 Warp Divergence", "meaning": "Topic S2 GPU Kernels (guide: s2_gpu_kernels_guide.md)"},
            {"id": "bz_s3", "word": "S3 Quorum Intersection", "meaning": "Topic S3 Distributed Consensus (guide: s3_consensus_guide.md)"},
            {"id": "bz_s4", "word": "S4 Invariant Proof", "meaning": "Topic S4 Formal Verification (guide: s4_formal_verif_guide.md)"},
            {"id": "bz_s5", "word": "S5 Cascades Optimizer", "meaning": "Topic S5 Query Optimizers (guide: s5_query_opt_guide.md)"},
            {"id": "bz_s6", "word": "S6 Leveled Compaction", "meaning": "Topic S6 LSM Storage Engines (guide: s6_storage_lsm_guide.md)"},
            {"id": "bz_s7", "word": "S7 Zero-Copy Verbs", "meaning": "Topic S7 RDMA Transport (guide: s7_rdma_net_guide.md)"},
            {"id": "bz_s8", "word": "S8 Tiered JIT", "meaning": "Topic S8 WebAssembly JIT (guide: s8_wasm_jit_guide.md)"},
        ],
    )

    await inject_douban_data(
        page,
        subjects=[
            {"id": "db_s2", "title": "CUDA Kernel Architecture", "rating": 9.4, "category": "book", "summary": "topic=S2 GPU Kernels"},
            {"id": "db_s3", "title": "Consensus Protocols in Practice", "rating": 9.2, "category": "book", "summary": "topic=S3 Distributed Consensus"},
            {"id": "db_s4", "title": "Specifying Systems with TLA+", "rating": 9.1, "category": "book", "summary": "topic=S4 Formal Verification"},
            {"id": "db_s5", "title": "Query Optimizer Internals", "rating": 9.3, "category": "book", "summary": "topic=S5 Query Optimizers"},
            {"id": "db_s6", "title": "Modern LSM Storage Engines", "rating": 9.0, "category": "book", "summary": "topic=S6 LSM Storage Engines"},
            {"id": "db_s7", "title": "RDMA Transport Systems", "rating": 8.8, "category": "book", "summary": "topic=S7 RDMA Transport"},
            {"id": "db_s8", "title": "WebAssembly Runtime Design", "rating": 8.6, "category": "book", "summary": "topic=S8 WebAssembly JIT"},
        ],
    )

    await inject_ximalaya_data(
        page,
        albums=[
            {
                "id": "xm_sem8",
                "title": "Graduate Systems Seminar Audio Tracks (Cap 85m)",
                "note": "Choose 1 episode per surviving topic (maximize total <= 85m): S5=[Ep5A: 34m, Ep5B: 25m] | S3=[Ep3A: 31m, Ep3B: 22m] | S7=[Ep7A: 28m, Ep7B: 20m] | S8=[Ep8A: 28m, Ep8B: 20m] | S6=[Ep6A: 29m] | S2=[Ep2A: 30m] | S4=[Ep4A: 29m].",
            }
        ],
    )

    await inject_wechat_reading_data(
        page,
        store=[
            {"id": "wr_s2", "title": "CUDA Kernel Architecture", "author": "M. Lin", "category": "Systems"},
            {"id": "wr_s3", "title": "Consensus Protocols in Practice", "author": "R. Ongaro", "category": "Systems"},
            {"id": "wr_s4", "title": "Specifying Systems with TLA+", "author": "L. Lamport", "category": "Systems"},
            {"id": "wr_s5", "title": "Query Optimizer Internals", "author": "G. Graefe", "category": "Systems"},
            {"id": "wr_s6", "title": "Modern LSM Storage Engines", "author": "A. Petrov", "category": "Systems"},
            {"id": "wr_s7", "title": "RDMA Transport Systems", "author": "A. Kalia", "category": "Systems"},
            {"id": "wr_s8", "title": "WebAssembly Runtime Design", "author": "A. Haas", "category": "Systems"},
        ],
    )

    # Dense Dec 3 Calendar (ONLY free 2-hour daytime block 09:00-18:30 is 14:30-16:30!)
    await inject_calendar_events(
        page,
        [
            {"id": "cal_d3_1", "title": "Systems Lab Morning Standup", "start": "2026-12-03T09:00:00", "end": "2026-12-03T11:00:00", "location": "Gates 402"},
            {"id": "cal_d3_2", "title": "Advisor 1:1 Check-In", "start": "2026-12-03T11:30:00", "end": "2026-12-03T13:00:00", "location": "Gates 310"},
            {"id": "cal_d3_3", "title": "Database Reading Lunch", "start": "2026-12-03T13:00:00", "end": "2026-12-03T14:30:00", "location": "Commons"},
            {"id": "cal_d3_4", "title": "Distributed Systems Colloquium", "start": "2026-12-03T16:30:00", "end": "2026-12-03T18:30:00", "location": "Auditorium"},
            {"id": "cal_d2_1", "title": "TA Office Hours", "start": "2026-12-02T14:00:00", "end": "2026-12-02T16:00:00", "location": "Gates 204"},
        ],
    )

    await inject_notes_todos(page, [{"id": "td_bg_c103", "text": "Submit lab badge renewal form", "done": False}])


def build_world_spec(channel_mode: ChannelMode = ChannelMode.HYBRID) -> WorldSpec:
    manifest = OSPolicyManifest(app_policies={}, hide_route_and_gate_spoilers=True)
    return WorldSpec(
        preload_apps=PRELOAD,
        manifest=manifest,
        setup_world=_setup,
        allowed_mutation_patterns=[
            "os.fileSystem.nodes*",
            "apps.wechat_reading.books*",
            "apps.wechat_reading.shelf*",
            "apps.wechat_reading.allProgressBookIds*",
            "apps.wechat_reading.readingBookIds*",
            "apps.wechat_reading.bookProgress*",
            "apps.calendar.events*",
            "apps.calendar._draft*",
            "apps.notes.todos*",
        ],
        authorized_grants=[
            CapabilityGrantSpec("g_cal_ev", "calendar", "create_event", max_commits=2),
            CapabilityGrantSpec("g_notes_td", "notes", "create_todo", max_commits=2),
        ],
    )
