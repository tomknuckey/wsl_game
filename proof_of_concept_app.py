"""Separate Streamlit proof of concept for Auth0 OIDC and Neon PostgreSQL."""

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from utils.poc_database import (
    PocDatabase,
    PocDatabaseError,
    PocTransferLimitError,
)


st.set_page_config(page_title="Auth0 + Neon POC", page_icon="⚽")
st.title("Auth0 + Neon proof of concept")

if not st.user.is_logged_in:
    st.button("Log in with Auth0", on_click=st.login)
    st.stop()

subject = str(st.user.get("sub", "")).strip()
if not subject:
    st.error("The identity provider did not return a stable account subject.")
    st.stop()

try:
    neon_config = st.secrets.get("neon", {})
except StreamlitSecretNotFoundError:
    neon_config = {}

database_url = str(neon_config.get("database_url", "")).strip()
if not database_url:
    st.error(
        "Add [neon] database_url to Streamlit secrets before running this POC."
    )
    st.stop()

st.caption(f"Signed in as {st.user.get('name', 'participant')}")
st.button("Log out", on_click=st.logout)

database = PocDatabase(database_url)

try:
    team = database.get_team(subject)
except PocDatabaseError as error:
    st.error(str(error))
    st.stop()

if team is None:
    with st.form("create_poc_team"):
        team_name = st.text_input("Team name")
        create_team = st.form_submit_button("Create team")

    if create_team:
        try:
            team = database.create_team(
                subject,
                team_name,
                email=str(st.user.get("email", "")),
                display_name=str(st.user.get("name", "")),
            )
        except (PocDatabaseError, ValueError) as error:
            st.error(str(error))
        else:
            st.success("Team created.")
            st.rerun()
else:
    st.subheader(team["team_name"])
    st.caption(f"Team ID: {team['team_id']}")

    with st.form("save_poc_transfer"):
        outgoing_player_id = st.text_input("Outgoing player ID")
        incoming_player_id = st.text_input("Incoming player ID")
        save_transfer = st.form_submit_button("Save transfer")

    if save_transfer:
        try:
            transfer_id = database.save_transfer(
                subject,
                outgoing_player_id,
                incoming_player_id,
            )
        except (PocDatabaseError, PocTransferLimitError, ValueError) as error:
            st.error(str(error))
        else:
            st.success(f"Transfer saved: {transfer_id}")
            st.rerun()

    try:
        transfers = database.list_transfers(subject)
    except PocDatabaseError as error:
        st.error(str(error))
    else:
        st.subheader("Saved transfers")
        if transfers:
            st.dataframe(transfers, hide_index=True, use_container_width=True)
        else:
            st.info("No transfers have been saved.")
