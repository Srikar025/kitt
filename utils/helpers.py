"""
Helper utilities for Kitchen Talk Recorder.
"""

import os
import uuid
import tempfile
from typing import Tuple, Optional
import streamlit as st
from config.settings import CHUNK_SIZE, MAX_FILE_SIZE, SUPPORTED_AUDIO_FORMATS


def generate_upload_id() -> str:
    """Generate unique upload ID."""
    return str(uuid.uuid4())


def validate_audio_file(file) -> Tuple[bool, str]:
    """
    Validate uploaded audio file.

    Args:
        file: Streamlit uploaded file object

    Returns:
        Tuple[bool, str]: (is_valid, error_message)
    """
    if file is None:
        return False, "No file uploaded"

    # Check file extension
    file_extension = file.name.split(".")[-1].lower()
    if file_extension not in SUPPORTED_AUDIO_FORMATS:
        return (
            False,
            f"Unsupported file format. Supported formats: {', '.join(SUPPORTED_AUDIO_FORMATS)}",
        )

    # Check file size
    if file.size > MAX_FILE_SIZE:
        return (
            False,
            f"File size too large. Maximum size: {MAX_FILE_SIZE // (1024 * 1024)}MB",
        )

    return True, ""


def calculate_chunks(file_size: int) -> int:
    """Calculate number of chunks needed for file upload."""
    return (file_size + CHUNK_SIZE - 1) // CHUNK_SIZE


def save_uploaded_file(uploaded_file) -> Optional[str]:
    """
    Save uploaded file to temporary location.

    Args:
        uploaded_file: Streamlit uploaded file object

    Returns:
        Path to saved file or None if error
    """
    try:
        # Create temporary file
        suffix = f".{uploaded_file.name.split('.')[-1].lower()}"
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)

        # Write file content
        temp_file.write(uploaded_file.getvalue())
        temp_file.close()

        return temp_file.name
    except Exception as e:
        st.error(f"Failed to save uploaded file: {str(e)}")
        return None


def cleanup_temp_file(file_path: str) -> None:
    """Clean up temporary file."""
    try:
        if file_path and os.path.exists(file_path):
            os.unlink(file_path)
    except Exception as e:
        st.warning(f"Failed to cleanup temp file: {str(e)}")


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format."""
    if size_bytes == 0:
        return "0B"

    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    size = float(size_bytes)

    while size >= 1024.0 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1

    return f"{size:.1f}{size_names[i]}"


def validate_form_data(
    recipe_name: str, contributor_name: str, transcribed_text: str
) -> Tuple[bool, str]:
    """
    Validate form data before submission.

    Returns:
        Tuple[bool, str]: (is_valid, error_message)
    """
    if not recipe_name.strip():
        return False, "Recipe name is required"

    if not contributor_name.strip():
        return False, "Contributor name is required"

    if not transcribed_text.strip():
        return False, "Transcribed text is required"

    return True, ""


def initialize_session_state():
    """Initialize session state variables."""
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    if "user_profile" not in st.session_state:
        st.session_state.user_profile = None

    if "transcribed_text" not in st.session_state:
        st.session_state.transcribed_text = ""

    if "live_text" not in st.session_state:
        st.session_state.live_text = ""

    if "live_partial" not in st.session_state:
        st.session_state.live_partial = ""

    if "live_audio_path" not in st.session_state:
        st.session_state.live_audio_path = None

    if "api_client" not in st.session_state:
        from utils.api_client import SwechaAPIClient

        api_client = SwechaAPIClient()

        # Check if API server is available
        is_healthy, health_message = api_client.check_health()

        if not is_healthy:
            st.error("❌ Cannot connect to Swecha API server")
            st.error(f"📍 Server: {api_client.base_url}")
            st.error(f"🔍 Error: {health_message}")
            st.markdown("---")
            st.markdown("### 🔧 **Required Actions:**")
            st.markdown("1. **Verify API URL** in your configuration")
            st.markdown("2. **Check internet connection**")
            st.markdown("3. **Ensure Swecha API server is running**")
            st.markdown("4. **Contact system administrator** if problem persists")
            st.stop()  # Stop execution if API is not available
        else:
            st.success(f"✅ Connected to Swecha API: {health_message}")

        st.session_state.api_client = api_client
        st.session_state.api_health_checked = True
