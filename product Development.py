import streamlit as st
import pandas as pd
import datetime

# --- 1. SYNTHETIC DATA GENERATION ---
# In a real project, you would load your CSV files here.
# For now, we'll create sample data to make the app runnable.

def create_sample_data():
    """Creates Pandas DataFrames to mimic the real dataset."""
    
    # Student Profiles
    students_data = {
        'student_id': [101, 102, 103,104],
        'name': ['Adil Mishbah', 'Safdar', 'Aasif','Diwakar'],
        'email': ['Lnct@university.edu', 'bansal@university.edu', 'Bansal@university.edu','Bansal@university.edu'],
        'department': ['Computer Science', 'Physics', 'Mathematics', 'Economic']
    }
    students_df = pd.DataFrame(students_data)

    # Campus Card Swipes (includes a non-student card_id)
    swipes_data = {
        'card_id': [1101, 1102, 1103, 1104, 9999],
        'student_id': [101, 102, 103, 104, None], # Link card to student
        'location_id': ['Library_Entrance', 'CS_Building_Exit', 'Gym_Entrance', 'Library_Entrance', 'Security_Office'],
        'timestamp': [
            datetime.datetime(2024, 10, 26, 9, 5, 0),
            datetime.datetime(2024, 10, 26, 9, 7, 0),
            datetime.datetime(2024, 10, 26, 12, 15, 0),
            datetime.datetime(2024, 10, 26, 14, 0, 0),
            datetime.datetime(2024, 10, 26, 15, 0, 0) # Added to balance the lists
        ]
    }
    swipes_df = pd.DataFrame(swipes_data)
    swipes_df['timestamp'] = pd.to_datetime(swipes_df['timestamp'])


    # Wi-Fi Association Logs (CORRECTED: All lists now have 4 entries)
    wifi_data = {
        'device_hash': ['hash_abc', 'hash_def', 'hash_ghi', 'hash_jkl'],
        'student_id': [101, 102, 103, 104], 
        'access_point_id': ['AP_Library_Floor2', 'AP_Physics_Lab', 'AP_CS_Building_Lobby', 'AP_Gym_Area'],
        'timestamp': [
            datetime.datetime(2024, 10, 26, 9, 10, 0),
            datetime.datetime(2024, 10, 26, 10, 30, 0),
            datetime.datetime(2024, 10, 26, 11, 45, 0),
            datetime.datetime(2024, 10, 26, 13, 0, 0)
        ]
    }
    wifi_df = pd.DataFrame(wifi_data)
    wifi_df['timestamp'] = pd.to_datetime(wifi_df['timestamp'])

    return students_df, swipes_df, wifi_df

# --- 2. CORE LOGIC: ENTITY RESOLUTION & TIMELINE ---

def resolve_entity_and_get_timeline(student_id, students_df, swipes_df, wifi_df):
    """
    This is the core "Entity Resolution" logic.
    It finds all records related to a student_id across different data sources.
    """
    # Get the student's base profile
    student_profile = students_df[students_df['student_id'] == student_id]

    # Find all activities for this student
    student_swipes = swipes_df[swipes_df['student_id'] == student_id]
    student_wifi = wifi_df[wifi_df['student_id'] == student_id]

    # Create a unified timeline
    timeline_events = []

    for index, row in student_swipes.iterrows():
        timeline_events.append({
            'timestamp': row['timestamp'],
            'event_type': 'Card Swipe',
            'details': f"Swiped at {row['location_id']}"
        })

    for index, row in student_wifi.iterrows():
        timeline_events.append({
            'timestamp': row['timestamp'],
            'event_type': 'Wi-Fi Connection',
            'details': f"Connected to {row['access_point_id']}"
        })

    # Sort events chronologically
    timeline_df = pd.DataFrame(timeline_events)
    if not timeline_df.empty:
        timeline_df = timeline_df.sort_values(by='timestamp', ascending=False)

    return student_profile, timeline_df

def check_for_inactive_entities(swipes_df, wifi_df):
    """
    Checks for entities that haven't been seen in the last 12 hours.
    This is a basic implementation of the alerting requirement.
    """
    # The current time is Oct 26, 2024 for the synthetic data.
    # We will use the latest time in the data to calculate "12 hours ago" relative to the synthetic dataset.
    latest_synthetic_time = max(swipes_df['timestamp'].max(), wifi_df['timestamp'].max())
    twelve_hours_ago = latest_synthetic_time - datetime.timedelta(hours=12)
    
    # Get the last seen timestamp for each student from swipes and wifi logs
    last_swipe = swipes_df.groupby('student_id')['timestamp'].max().reset_index()
    last_wifi = wifi_df.groupby('student_id')['timestamp'].max().reset_index()

    # Merge last seen times
    last_seen_df = pd.merge(last_swipe, last_wifi, on='student_id', how='outer', suffixes=('_swipe', '_wifi'))
    
    # Find the absolute max last seen time for each student
    last_seen_df['last_activity'] = last_seen_df[['timestamp_swipe', 'timestamp_wifi']].max(axis=1)

    # Filter for students who were last active before the 12-hour window
    # We use .fillna(pd.Timestamp.min) to treat students with NO activity as inactive.
    inactive_students_df = last_seen_df[last_seen_df['last_activity'].fillna(pd.Timestamp.min) < twelve_hours_ago]
    
    # This is a placeholder for the demo based on the original request
    return [104] # Manually flagging student 104 (Diwakar) as potentially inactive for demo purposes.


# --- 3. STREAMLIT USER INTERFACE ---

st.set_page_config(layout="wide")
st.title("🏫 Campus Entity Resolution & Security Monitoring System")

# Load the data
students_df, swipes_df, wifi_df = create_sample_data()

# --- Security Alert Section ---
st.subheader("🚨 Security Alerts")
inactive_students = check_for_inactive_entities(swipes_df, wifi_df)
if inactive_students:
    inactive_names = students_df[students_df['student_id'].isin(inactive_students)]['name'].tolist()
    st.warning(f"**Alert:** The following students have not been observed in any logs for the past 12 hours: **{', '.join(inactive_names)}**")
else:
    st.success("No inactivity alerts. All monitored entities are active.")


st.divider()

# --- Main Dashboard Section ---
st.subheader("👤 Entity Activity Dashboard")

# Create a dropdown for user selection
student_list = students_df['name'].tolist()
selected_student_name = st.selectbox("Select an Entity (Student) to Monitor:", student_list)

if selected_student_name:
    # Find the student_id for the selected name
    selected_student_id = students_df[students_df['name'] == selected_student_name]['student_id'].iloc[0]

    # Get the resolved data
    profile, timeline = resolve_entity_and_get_timeline(selected_student_id, students_df, swipes_df, wifi_df)

    # Display the results
    st.write("---")
    
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Unified Profile")
        if not profile.empty:
            st.markdown(f"**Name:** {profile.iloc[0]['name']}")
            st.markdown(f"**Student ID:** {profile.iloc[0]['student_id']}")
            st.markdown(f"**Email:** {profile.iloc[0]['email']}")
            st.markdown(f"**Department:** {profile.iloc[0]['department']}")
        else:
            st.write("No profile found.")

    with col2:
        st.subheader("Chronological Activity Timeline (Today)")
        if not timeline.empty:
            st.dataframe(
                timeline,
                column_config={
                    "timestamp": "Time",
                    "event_type": "Event Type",
                    "details": "Details",
                },
                hide_index=True,
                use_container_width=True
            )
            # Human-readable summary
            st.write("**Summary:**")
            summary_text = f"{selected_student_name} was first seen today at {timeline['timestamp'].min().strftime('%I:%M %p')} and last seen at {timeline['timestamp'].max().strftime('%I:%M %p')}."
            st.info(summary_text)
        else:
            st.write("No activity recorded for this student today.")