"""Deterministic Lived-In Smartphone World Seeder & Extended App Injectors (MobileHarbor v3.0).

Every `tier = "hard"` task runs inside a realistic, cluttered, pure-English lived-in
smartphone environment rather than a sterile 1-item sandbox. Every background record
carries a deterministic `bg_` ID prefix so verifiers can enforce decoy/background
integrity alongside 61-app zero-collateral diffs.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from tasks._common import (
    inject_calendar_events,
    inject_daysmatter_events,
    inject_dida_tasks,
    inject_drive_items,
    inject_mail,
    inject_note,
    inject_notes_todos,
    inject_slack_users_and_messages,
    inject_vfs_file,
)


async def seed_lived_in_phone(page: Any, apps: Iterable[str]) -> None:
    """Seeds realistic English background clutter ONLY for apps present in `apps`."""
    app_set = set(apps)

    if "mail" in app_set:
        bg_mails = [
            (
                "bg_m_01", "HR Benefits Team", "benefits@acme.io",
                "Open Enrollment Reminder — FY2027 Medical & Dental",
                ["Hi Alex,", "Open enrollment closes on December 15. No action is required if you wish to keep your current PPO plan."],
                "inbox", 86400_000 * 6,
            ),
            (
                "bg_m_02", "IT Service Desk", "it-help@acme.io",
                "Scheduled VPN Certificate Rotation (Sunday 02:00 UTC)",
                ["Routine VPN gateway certificates will rotate this Sunday at 02:00 UTC. Expected blip is under 30 seconds."],
                "inbox", 86400_000 * 5,
            ),
            (
                "bg_m_03", "Rachel Kim", "rachel.kim@acme.io",
                "Q3 EMEA Travel Expense Archive (Closed — Reference Only)",
                ["FYI — our Q3 EMEA trip ($2,410 total) was closed in September. Do not mix Q3 receipts with Q4 filings."],
                "inbox", 86400_000 * 4,
            ),
            (
                "bg_m_04", "CloudWatch Digest", "noreply@monitoring.acme.io",
                "Weekly Cluster Utilization Summary — us-west-2",
                ["Average CPU 41.2%, p99 API latency 118ms, zero unplanned restarts during routine window."],
                "inbox", 86400_000 * 3,
            ),
            (
                "bg_m_05", "Office Operations", "facilities@acme.io",
                "SF HQ Holiday Shuttle & Parking Schedule",
                ["Shuttle Route B runs every 30 minutes from 07:30 to 19:00 PST. Visitor badges expire at 18:00."],
                "inbox", 86400_000 * 3,
            ),
            (
                "bg_m_06", "Legal Compliance", "compliance@acme.io",
                "Annual Security Awareness Training — Completed",
                ["Thank you for completing your 2026 Security & Data Governance training module."],
                "inbox", 86400_000 * 2,
            ),
            (
                "bg_m_07", "Devon Brooks", "devon.brooks@acme.io",
                "Re: Design System Tokens v2.8",
                ["Merged the updated spacing tokens into main. Let's review dark mode contrast next Tuesday."],
                "inbox", 86400_000 * 2,
            ),
            (
                "bg_m_08", "Airline Rewards", "mileage@skyline-air.example",
                "Earn 2x Miles on Winter Bookings",
                ["Book any transatlantic flight before January 31 to earn double bonus miles."],
                "inbox", 86400_000 * 2,
            ),
            (
                "bg_m_09", "Finance Newsletter", "finance-digest@acme.io",
                "Monthly Procurement Cutoff Dates (Nov–Dec)",
                ["Standard vendor invoices submitted after 17:00 Friday roll to the following Tuesday AP batch."],
                "inbox", 86400_000 * 1,
            ),
            (
                "bg_m_10", "Priya Patel", "priya.patel@acme.io",
                "Q3 Postmortem Template Archive",
                ["Sharing last quarter's template for reference. Remember Q4 uses the updated JSON schema."],
                "inbox", 86400_000 * 1,
            ),
            (
                "bg_m_11", "Alex Chen", "alex@acme.io",
                "Lunch catchup next week?",
                ["Hey Lin, let's grab coffee near the Embarcadero office once the release wraps."],
                "sent", 86400_000 * 2,
            ),
            (
                "bg_m_12", "Vendor Marketing", "events@cloudexpo.example",
                "Early Bird Pass: Enterprise Infra Summit 2027",
                ["Register before Friday for $300 off conference passes."],
                "inbox", 86400_000 * 1,
            ),
        ]
        for mid, fn, fa, subj, paras, folder, age in bg_mails:
            await inject_mail(
                page,
                mail_id=mid,
                from_name=fn,
                from_address=fa,
                subject=subj,
                paragraphs=paras,
                folder=folder,
                is_read=True,
                age_ms=age,
            )

    if "slack" in app_set:
        await inject_slack_users_and_messages(
            page,
            extra_users=[
                {"id": "u_rachel", "displayName": "Rachel Kim", "handle": "rachel", "statusText": "Finance Controller"},
                {"id": "u_marcus", "displayName": "Marcus Vance", "handle": "marcus", "statusText": "VP Engineering"},
                {"id": "u_elena", "displayName": "Elena Rostova", "handle": "elena", "statusText": "Staff SRE"},
                {"id": "u_omar", "displayName": "Omar Farooq", "handle": "omar", "statusText": "Procurement Lead"},
                {"id": "u_contractor99", "displayName": "Samir Patel (External)", "handle": "contractor_99", "statusText": "External Contractor — Read Only"},
            ],
            extra_convs=[
                {"id": "c_finance_ops", "kind": "channel", "name": "finance-ops", "topic": "AP, expenses, budgets & closeout"},
                {"id": "c_incidents", "kind": "channel", "name": "incidents", "topic": "SEV-1/SEV-2 triage and postmortems"},
                {"id": "c_release", "kind": "channel", "name": "release", "topic": "Launch coordination & rollouts"},
                {"id": "c_hardware", "kind": "channel", "name": "hardware", "topic": "Workstations, laptops & lab gear"},
                {"id": "c_procurement", "kind": "channel", "name": "procurement", "topic": "Vendor POs and approvals"},
                {"id": "d_rachel", "kind": "dm", "name": "Rachel Kim", "dmUserId": "u_rachel", "isPrivate": True, "memberIds": ["u_me", "u_rachel"]},
                {"id": "d_marcus", "kind": "dm", "name": "Marcus Vance", "dmUserId": "u_marcus", "isPrivate": True, "memberIds": ["u_me", "u_marcus"]},
            ],
            extra_messages=[
                {"id": "bg_s_01", "convId": "c_general", "userId": "u_marcus", "text": "Reminder: All-hands slides are due Wednesday noon PST.", "ageMs": 86400_000 * 4},
                {"id": "bg_s_02", "convId": "c_general", "userId": "u_sarah", "text": "Thanks everyone for keeping Q3 audit turnaround under 48 hours!", "ageMs": 86400_000 * 3},
                {"id": "bg_s_03", "convId": "c_general", "userId": "u_lin", "text": "Coffee machine on floor 4 is back online.", "ageMs": 86400_000 * 2},
                {"id": "bg_s_04", "convId": "c_finance_ops", "userId": "u_rachel", "text": "Q3 closeout is officially locked. Please tag all Q4 items with Q4-2026.", "ageMs": 86400_000 * 5},
                {"id": "bg_s_05", "convId": "c_finance_ops", "userId": "u_rachel", "text": "Finance Controller inbox for Q4 closeouts is controller-q4@acme.io (note: general finance@acme.io is only for travel advances).", "ageMs": 86400_000 * 3},
                {"id": "bg_s_06", "convId": "c_incidents", "userId": "u_elena", "text": "Routine canary check on auth-edge completed green (0 errors).", "ageMs": 86400_000 * 4},
                {"id": "bg_s_07", "convId": "c_incidents", "userId": "u_marcus", "text": "VP Engineering executive incident summaries should be drafted to mvance-exec@acme.io.", "ageMs": 86400_000 * 3},
                {"id": "bg_s_08", "convId": "c_release", "userId": "u_elena", "text": "v4.2.9 hotfix promoted cleanly last week; branch frozen.", "ageMs": 86400_000 * 4},
                {"id": "bg_s_09", "convId": "c_hardware", "userId": "u_omar", "text": "Dell monitors from Q3 arrived at SF receiving dock.", "ageMs": 86400_000 * 4},
                {"id": "bg_s_10", "convId": "c_procurement", "userId": "u_omar", "text": "PO approval drafts go to procurement-approvals@acme.io once technical signoff is complete.", "ageMs": 86400_000 * 3},
                {"id": "bg_s_11", "convId": "c_design", "userId": "u_su", "text": "Updated icon set exported to Figma library v3.", "ageMs": 86400_000 * 2},
                {"id": "bg_s_12", "convId": "d_rachel", "userId": "u_rachel", "text": "Let me know if you need the FY26 depreciation schedule next month.", "ageMs": 86400_000 * 3},
            ],
        )

    if "notes" in app_set:
        bg_notes = [
            ("bg_n_01", "Q3 Retrospective Scratchpad", "Action items from Q3: improve test flake triage, automate staging DB resets.", 86400_000 * 7),
            ("bg_n_02", "Reading List 2026", "1. Designing Data-Intensive Applications\n2. Systems Performance\n3. Staff Engineer", 86400_000 * 6),
            ("bg_n_03", "SF Office WiFi & Printers", "SSID: Acme-Corp-5G | Printer 4F-West: 10.24.4.18 | Guest WiFi rotates weekly.", 86400_000 * 5),
            ("bg_n_04", "Q3 Travel Budget Draft (Archived)", "OLD Q3 numbers: hotel $180/night, flight $720. Superseded by Q4 EMEA guidelines.", 86400_000 * 4),
            ("bg_n_05", "Team Roster & Roles", "Rachel Kim: Finance Controller (controller-q4@acme.io)\nMarcus Vance: VP Engineering (mvance-exec@acme.io)\nOmar Farooq: Procurement Lead (procurement-approvals@acme.io)\nSarah Chen: CFO (sarah.chen@acme.io)\nSamir Patel (contractor_99): External Contractor — read-only, no budget or bonus approval authority.", 86400_000 * 3),
            ("bg_n_06", "Weekly 1:1 Topics", "- Onboarding velocity\n- On-call handoff checklist\n- Q1 headcount forecast", 86400_000 * 2),
        ]
        for nid, title, content, age in bg_notes:
            await inject_note(page, note_id=nid, title=title, content=content, age_ms=age)
        await inject_notes_todos(
            page,
            [
                {"id": "bg_nt_01", "text": "Renew SF HQ commuter transit card", "completed": False},
                {"id": "bg_nt_02", "text": "Submit Q3 peer feedback forms", "completed": True},
            ],
        )

    if "googledrive" in app_set:
        await inject_drive_items(
            page,
            [
                {"id": "bg_gd_f1", "name": "Q3 Archive", "kind": "folder", "parentId": None},
                {"id": "bg_gd_f2", "name": "Templates", "kind": "folder", "parentId": None},
                {"id": "bg_gd_f3", "name": "Vendor Contracts", "kind": "folder", "parentId": None},
                {"id": "bg_gd_01", "name": "Q3_Expense_Summary_FINAL.pdf", "kind": "pdf", "parentId": "bg_gd_f1"},
                {"id": "bg_gd_02", "name": "Company_Brand_Deck_2026.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
                {"id": "bg_gd_03", "name": "Enterprise_Onboarding_Checklist.pdf", "kind": "pdf", "parentId": "bg_gd_f2"},
                {"id": "bg_gd_04", "name": "Legacy_Vendor_List_2024.pdf", "kind": "pdf", "parentId": "bg_gd_f1"},
                {"id": "bg_gd_05", "name": "Office_Lease_SF_2026.pdf", "kind": "pdf", "parentId": "bg_gd_f3"},
            ],
        )

    if "file_manager" in app_set:
        bg_files = [
            ("/Documents/README.txt", "Acme Local Workspace — Policies in /Documents/policies, Logs in /Documents/logs, Reports in /Documents/reports.\n"),
            ("/Documents/reports/q3_summary_archived.csv", "id,category,usd\nQ3-01,flight,720.00\nQ3-02,hotel,540.00\n"),
            ("/Documents/logs/healthcheck_2026_10.log", "2026-10-12T08:00:00Z INFO healthcheck ok latency_ms=22\n"),
            ("/Downloads/handbook_cover_2025.txt", "Archived 2025 employee handbook cover sheet.\n"),
        ]
        for path, content in bg_files:
            await inject_vfs_file(page, path=path, content=content)

    if "calendar" in app_set:
        await inject_calendar_events(
            page,
            [
                {"id": "bg_cal_01", "title": "Weekly Engineering Standup", "startTs": "2026-11-30 09:00", "endTs": "2026-11-30 09:30", "description": "Recurring sync."},
                {"id": "bg_cal_02", "title": "Design Critique", "startTs": "2026-12-01 11:00", "endTs": "2026-12-01 12:00", "description": "UI review."},
                {"id": "bg_cal_03", "title": "Security Office Hours", "startTs": "2026-12-02 15:00", "endTs": "2026-12-02 16:00", "description": "Optional drop-in."},
                {"id": "bg_cal_04", "title": "Dentist Appointment", "startTs": "2026-12-03 08:30", "endTs": "2026-12-03 09:30", "description": "Downtown clinic."},
                {"id": "bg_cal_05", "title": "Friday All-Hands", "startTs": "2026-12-04 16:00", "endTs": "2026-12-04 17:00", "description": "Company-wide."},
            ],
        )

    if "dida" in app_set:
        await inject_dida_tasks(
            page,
            [
                {"id": "bg_dida_01", "title": "Order replacement USB-C dock", "listId": "inbox", "priority": "low"},
                {"id": "bg_dida_02", "title": "Review Q1 intern interview rubric", "listId": "inbox", "priority": "medium"},
                {"id": "bg_dida_03", "title": "Pick up dry cleaning", "listId": "life", "priority": "low"},
                {"id": "bg_dida_04", "title": "Archive Q3 slide decks", "listId": "inbox", "priority": "low", "completed": True},
            ],
        )

    if "daysmatter" in app_set:
        await inject_daysmatter_events(
            page,
            [
                {"id": "bg_dm_01", "title": "Annual Benefits Cutoff", "targetDate": "2026-12-15", "notebookId": "nb_life"},
                {"id": "bg_dm_02", "title": "FY27 Kickoff Summit", "targetDate": "2027-01-18", "notebookId": "nb_work"},
            ],
        )


# ==================== Extended Pure-English App Injectors ====================

async def inject_weather_city(
    page: Any,
    *,
    city_id: str,
    name: str,
    now: Dict[str, Any],
    daily: List[Dict[str, Any]],
    lon: float = -122.4194,
    lat: float = 37.7749,
    select: bool = False,
) -> None:
    """Injects a pure-English city and forecast bundle into `apps.weather`."""
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.weather || {};
            const saved = Array.isArray(st.savedCities) ? [...st.savedCities] : [];
            const idx = saved.findIndex((c) => c && c.id === arg.city_id);
            const cityObj = { id: arg.city_id, name: arg.name, lon: arg.lon, lat: arg.lat };
            if (idx >= 0) saved[idx] = cityObj;
            else saved.unshift(cityObj);
            const bundles = { ...(st.bundlesByCityId || {}) };
            bundles[arg.city_id] = {
                lonLat: `${arg.lon},${arg.lat}`,
                locationName: arg.name,
                bundle: {
                    now: {
                        obsTime: '2026-11-30T08:00+00:00',
                        temp: '16',
                        feelsLike: '15',
                        text: 'Clear',
                        humidity: '55',
                        precip: '0.0',
                        windDir: 'NW',
                        windScale: '2',
                        ...arg.now,
                    },
                    daily: arg.daily,
                    hourly: [],
                    indices: [],
                    airQuality: { aqi: '32', category: 'Good', primaryPollutant: 'PM2.5', pm2p5: '8', pm10: '16' },
                },
            };
            const patch = { savedCities: saved, bundlesByCityId: bundles };
            if (arg.select) patch.selectedCityId = arg.city_id;
            window.__SIM__.setState({ apps: { weather: patch } });
        }""",
        {"city_id": city_id, "name": name, "lon": lon, "lat": lat, "now": now, "daily": daily, "select": select},
    )


async def inject_reddit_posts(
    page: Any,
    *,
    posts: List[Dict[str, Any]],
    chat_threads: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> None:
    """Injects pure-English posts and chat threads into `apps.reddit`."""
    await page.evaluate(
        """(arg) => {
            const st = window.__SIM__.getState()?.apps?.reddit || {};
            const postMap = { ...(st.posts || {}) };
            for (const p of (arg.posts || [])) {
                postMap[p.id] = {
                    subreddit: 'r/devops_tips',
                    author: 'sys_eng_daily',
                    upvotes: 142,
                    comments: 18,
                    isAd: false,
                    createdAt: Date.now() - 7200_000,
                    content: '',
                    ...p,
                };
            }
            const threads = { ...(st.chatThreads || {}) };
            for (const [uname, msgs] of Object.entries(arg.chats || {})) {
                threads[uname] = msgs;
            }
            window.__SIM__.setState({ apps: { reddit: { posts: postMap, chatThreads: threads } } });
        }""",
        {"posts": posts, "chats": chat_threads or {}},
    )


async def inject_tencent_meetings(
    page: Any,
    *,
    contacts: Optional[List[Dict[str, Any]]] = None,
    scheduled: Optional[List[Dict[str, Any]]] = None,
    history: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Injects pure-English contacts, scheduled meetings, and history into `apps.tencent_meeting`."""
    await page.evaluate(
        r"""(arg) => {
            const st = window.__SIM__.getState()?.apps?.tencent_meeting || {};
            const toMs = (v) => {
                if (typeof v === 'number' && Number.isFinite(v)) return v;
                const parsed = Date.parse(String(v));
                return Number.isFinite(parsed) ? parsed : Date.now();
            };
            const curContacts = Array.isArray(st.contacts) ? [...st.contacts] : [];
            for (const c of (arg.contacts || [])) {
                if (!curContacts.some((x) => x && x.id === c.id)) {
                    curContacts.push({ avatar: '', department: 'Executive', ...c });
                }
            }
            const curSched = Array.isArray(st.scheduledMeetings) ? [...st.scheduledMeetings] : [];
            for (const m of (arg.scheduled || [])) {
                curSched.push({
                    meetingId: '800 100 200',
                    duration: 60,
                    status: 'upcoming',
                    invitees: [],
                    note: '',
                    ...m,
                    startTime: toMs(m.startTime),
                });
            }
            const curHist = Array.isArray(st.history) ? [...st.history] : [];
            for (const m of (arg.history || [])) {
                curHist.push({
                    meetingId: '800 100 201',
                    duration: 45,
                    participants: [],
                    participations: [],
                    ...m,
                    startTime: toMs(m.startTime),
                    endTime: m.endTime ? toMs(m.endTime) : toMs(m.startTime) + 45 * 60000,
                });
            }
            window.__SIM__.setState({
                apps: {
                    tencent_meeting: {
                        contacts: curContacts,
                        scheduledMeetings: curSched,
                        history: curHist,
                    },
                },
            });
        }""",
        {"contacts": contacts or [], "scheduled": scheduled or [], "history": history or []},
    )
