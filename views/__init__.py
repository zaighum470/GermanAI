"""Authenticated Streamlit pages.

Each module exposes a zero-argument ``render()`` callable that is registered
with ``st.navigation`` in ``backend/ui/navigation.py``. The entrypoint owns the
authentication gate, so page modules can assume a signed-in student.
"""
