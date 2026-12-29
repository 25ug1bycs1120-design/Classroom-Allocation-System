import re
import sqlite3

import pandas as pd
import streamlit as st

import database


st.set_page_config(
    page_title="Classroom Allocation System",
    page_icon="🏫",
    layout="wide",
)


def validate_fields(faculty: str, room: str, subject: str, time_slot: str) -> None:
    if not faculty.strip():
        raise ValueError("Faculty name is required.")
    if not re.fullmatch(r"[A-Za-z][A-Za-z .'’-]{1,79}", faculty.strip()):
        raise ValueError("Faculty name must be 2-80 letters and valid name characters.")
    if not room.strip():
        raise ValueError("Room number is required.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _/-]{0,19}", room.strip()):
        raise ValueError("Room number must be 1-20 letters, digits, spaces, _ or /.")
    if not subject.strip():
        raise ValueError("Subject is required.")
    if len(subject.strip()) > 100:
        raise ValueError("Subject cannot exceed 100 characters.")
    database.parse_time_slot(time_slot)


def allocation_form(prefix: str, record: dict | None = None) -> dict:
    record = record or {}
    with st.form(key=f"{prefix}_form"):
        c1, c2 = st.columns(2)
        faculty = c1.text_input(
            "Faculty Name *",
            value=record.get("faculty_name", ""),
            placeholder="e.g., Dr. Maya Sharma",
        )
        room = c2.text_input(
            "Room Number *",
            value=record.get("room_number", ""),
            placeholder="e.g., A-101",
        )
        c3, c4 = st.columns(2)
        subject = c3.text_input(
            "Subject *",
            value=record.get("subject", ""),
            placeholder="e.g., Data Structures",
        )
        time_slot = c4.text_input(
            "Time Slot *",
            value=record.get("time_slot", ""),
            placeholder="09:00-10:30",
            help="Use 24-hour HH:MM-HH:MM format.",
        )
        status = st.selectbox(
            "Status",
            options=["Allocated", "Released"],
            index=0 if record.get("status", "Allocated") == "Allocated" else 1,
        )
        submitted = st.form_submit_button("Save Allocation", use_container_width=True)
    return {
        "submitted": submitted,
        "faculty_name": faculty,
        "room_number": room,
        "subject": subject,
        "time_slot": time_slot,
        "status": status,
    }


def records_to_dataframe(records):
    return pd.DataFrame(
        [dict(record) for record in records],
        columns=[
            "id",
            "faculty_name",
            "room_number",
            "subject",
            "time_slot",
            "status",
            "created_at",
            "updated_at",
        ],
    )


try:
    database.initialize_database()
except sqlite3.Error as exc:
    st.error(f"Database initialization failed: {exc}")
    st.stop()

st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(135deg, #f4f7fb 0%, #eaf1f8 100%); }
    [data-testid="stSidebar"] { background: #172b4d; }
    [data-testid="stSidebar"] * { color: #ffffff !important; }
    .metric-card { background: white; border-radius: 14px; padding: 18px;
                   box-shadow: 0 4px 18px rgba(31,45,61,.08); }
    h1, h2, h3 { color: #172b4d; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("🏫 Classroom")
    st.caption("Allocation Management")
    page = st.radio(
        "Navigation",
        ["Dashboard", "Add Allocation", "Manage Allocations"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("SQLite • Streamlit • Pandas")

if page == "Dashboard":
    st.title("Allocation Dashboard")
    st.caption("Monitor classroom allocation activity in real time.")
    try:
        counts = database.get_dashboard_counts()
        records = database.get_allocations()
    except sqlite3.Error as exc:
        st.error(f"Unable to load dashboard: {exc}")
        st.stop()

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Allocations", counts["total"])
    m2.metric("Allocated", counts["allocated"])
    m3.metric("Released", counts["released"])

    st.subheader("Allocation Overview")
    if records:
        df = records_to_dataframe(records)
        chart_df = df["status"].value_counts().rename_axis("Status").reset_index(name="Count")
        st.bar_chart(chart_df.set_index("Status"), use_container_width=True)
        st.dataframe(
            df[
                ["id", "faculty_name", "room_number", "subject", "time_slot", "status"]
            ].rename(columns={"id": "ID", "faculty_name": "Faculty", "room_number": "Room",
                               "subject": "Subject", "time_slot": "Time Slot"}),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No allocations yet. Add one to begin.")

elif page == "Add Allocation":
    st.title("Add New Allocation")
    st.caption("Create a classroom allocation. Overlapping active bookings are blocked.")
    values = allocation_form("add")
    if values["submitted"]:
        try:
            validate_fields(
                values["faculty_name"],
                values["room_number"],
                values["subject"],
                values["time_slot"],
            )
            allocation_id = database.add_allocation(
                values["faculty_name"],
                values["room_number"],
                values["subject"],
                values["time_slot"],
                values["status"],
            )
            st.success(f"Allocation #{allocation_id} saved successfully.")
        except (ValueError, sqlite3.Error) as exc:
            st.error(str(exc))

else:
    st.title("Manage Allocations")
    st.caption("Search, filter, edit, and delete allocation records.")

    try:
        all_records = database.get_allocations()
    except sqlite3.Error as exc:
        st.error(f"Unable to load allocations: {exc}")
        all_records = []

    df = records_to_dataframe(all_records)
    if not df.empty:
        f1, f2, f3 = st.columns(3)
        faculty_filter = f1.text_input("Search Faculty")
        room_filter = f2.text_input("Search Room")
        subject_filter = f3.text_input("Search Subject")
        f4, f5 = st.columns(2)
        slot_filter = f4.text_input("Search Time Slot")
        status_filter = f5.selectbox("Filter Status", ["All", "Allocated", "Released"])

        filtered = df.copy()
        if faculty_filter:
            filtered = filtered[
                filtered["faculty_name"].str.contains(faculty_filter, case=False, na=False)
            ]
        if room_filter:
            filtered = filtered[
                filtered["room_number"].str.contains(room_filter, case=False, na=False)
            ]
        if subject_filter:
            filtered = filtered[
                filtered["subject"].str.contains(subject_filter, case=False, na=False)
            ]
        if slot_filter:
            filtered = filtered[
                filtered["time_slot"].str.contains(slot_filter, case=False, na=False)
            ]
        if status_filter != "All":
            filtered = filtered[filtered["status"] == status_filter]

        st.subheader(f"{len(filtered)} matching record(s)")
        st.dataframe(
            filtered[
                ["id", "faculty_name", "room_number", "subject", "time_slot", "status"]
            ].rename(columns={"id": "ID", "faculty_name": "Faculty",
                               "room_number": "Room", "subject": "Subject",
                               "time_slot": "Time Slot"}),
            use_container_width=True,
            hide_index=True,
        )

        if not filtered.empty:
            selected_id = st.selectbox(
                "Select allocation to edit or delete",
                options=filtered["id"].tolist(),
                format_func=lambda value: f"#{value} — "
                f"{filtered.loc[filtered['id'] == value, 'faculty_name'].iloc[0]} — "
                f"{filtered.loc[filtered['id'] == value, 'room_number'].iloc[0]}",
            )
            record = database.get_allocation(int(selected_id))
            if record:
                tab_edit, tab_delete = st.tabs(["Edit", "Delete"])
                with tab_edit:
                    values = allocation_form("edit", dict(record))
                    if values["submitted"]:
                        try:
                            validate_fields(
                                values["faculty_name"],
                                values["room_number"],
                                values["subject"],
                                values["time_slot"],
                            )
                            database.update_allocation(
                                int(selected_id),
                                values["faculty_name"],
                                values["room_number"],
                                values["subject"],
                                values["time_slot"],
                                values["status"],
                            )
                            st.success(f"Allocation #{selected_id} updated.")
                            st.rerun()
                        except (ValueError, LookupError, sqlite3.Error) as exc:
                            st.error(str(exc))
                with tab_delete:
                    st.warning("Deleting permanently removes this allocation.")
                    if st.button("Delete Allocation", type="primary"):
                        try:
                            database.delete_allocation(int(selected_id))
                            st.success(f"Allocation #{selected_id} deleted.")
                            st.rerun()
                        except (LookupError, sqlite3.Error) as exc:
                            st.error(str(exc))
    else:
        st.info("No allocations found. Add a record to get started.")

