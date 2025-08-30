"""
API client for Swecha Corpus backend integration - Real Backend Only.
"""

import os
import requests
from typing import Optional, Dict, Any, Tuple
import streamlit as st
from config.settings import API_BASE_URL, CHUNK_SIZE


class SwechaAPIClient:
    """Client for interacting with Swecha Corpus API."""

    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.token = None

        # Configure SSL verification
        verify_ssl = os.getenv("VERIFY_SSL", "true").lower() == "true"
        self.session.verify = verify_ssl

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests."""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def check_health(self) -> Tuple[bool, str]:
        """Check if API server is available."""
        try:
            response = self._make_request("GET", "/health")
            if response.status_code == 200:
                return True, "API server is healthy"
            else:
                return False, f"API server returned status {response.status_code}"
        except Exception as e:
            return False, f"Cannot connect to API server at {self.base_url}: {str(e)}"

    def _make_request(self, method: str, endpoint: str, **kwargs) -> requests.Response:
        """Make HTTP request to API."""
        url = f"{self.base_url}{endpoint}"

        # Set default headers if not provided
        if "headers" not in kwargs:
            kwargs["headers"] = self._get_headers()

        # Set timeout
        if "timeout" not in kwargs:
            kwargs["timeout"] = 30

        try:
            response = self.session.request(method, url, **kwargs)
            return response
        except requests.exceptions.Timeout:
            error_msg = f"Request timeout connecting to {url}"
            st.error(error_msg)
            raise requests.exceptions.Timeout(error_msg)
        except requests.exceptions.RequestException as e:
            error_msg = f"API request failed: {str(e)}"
            st.error(error_msg)
            raise

    def login(self, username: str, password: str) -> Tuple[bool, str]:
        """
        Login user with phone/password.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            data = {
                "phone": username,
                "password": password,
            }  # Use phone field as per API spec
            response = self._make_request("POST", "/api/v1/auth/login", json=data)

            if response.status_code == 200:
                result = response.json()
                self.token = result.get("access_token")
                return True, "Login successful"
            else:
                error_msg = response.json().get("detail", "Login failed")
                return False, error_msg

        except Exception as e:
            return False, f"Login error: {str(e)}"

    def send_otp_login(self, phone_number: str) -> Tuple[bool, str]:
        """
        Send OTP for phone login.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            data = {"phone_number": phone_number}
            response = self._make_request(
                "POST", "/api/v1/auth/login/send-otp", json=data
            )

            if response.status_code == 200:
                return True, "OTP sent successfully"
            else:
                error_msg = response.json().get("detail", "Failed to send OTP")
                return False, error_msg

        except Exception as e:
            return False, f"OTP send error: {str(e)}"

    def verify_otp_login(self, phone_number: str, otp: str) -> Tuple[bool, str]:
        """
        Verify OTP for phone login.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            data = {
                "phone_number": phone_number,
                "otp_code": otp,
            }  # Use otp_code as per API spec
            response = self._make_request(
                "POST", "/api/v1/auth/login/verify-otp", json=data
            )

            if response.status_code == 200:
                result = response.json()
                self.token = result.get("access_token")
                return True, "Login successful"
            else:
                error_msg = response.json().get("detail", "OTP verification failed")
                return False, error_msg

        except Exception as e:
            return False, f"OTP verification error: {str(e)}"

    def send_otp_signup(self, phone_number: str) -> Tuple[bool, str]:
        """
        Send OTP for phone signup.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            data = {"phone_number": phone_number}
            response = self._make_request(
                "POST", "/api/v1/auth/signup/send-otp", json=data
            )

            if response.status_code == 200:
                return True, "OTP sent successfully"
            else:
                error_msg = response.json().get("detail", "Failed to send OTP")
                return False, error_msg

        except Exception as e:
            return False, f"OTP send error: {str(e)}"

    def verify_otp_signup(
        self, phone_number: str, otp: str, name: str, password: str
    ) -> Tuple[bool, str]:
        """
        Verify OTP and complete signup.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            data = {
                "phone_number": phone_number,
                "otp_code": otp,  # Use otp_code as per API spec
                "name": name,
                "password": password,
            }
            response = self._make_request(
                "POST", "/api/v1/auth/signup/verify-otp", json=data
            )

            if response.status_code == 200:
                result = response.json()
                self.token = result.get("access_token")
                return True, "Account created successfully"
            else:
                error_msg = response.json().get("detail", "Signup failed")
                return False, error_msg

        except Exception as e:
            return False, f"Signup error: {str(e)}"

    def get_user_profile(self) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Get user profile information.

        Returns:
            Tuple[bool, Optional[Dict]]: (success, profile_data)
        """
        try:
            response = self._make_request("GET", "/api/v1/auth/me")

            if response.status_code == 200:
                return True, response.json()
            else:
                return False, None

        except Exception as e:
            st.error(f"Failed to get user profile: {str(e)}")
            return False, None

    def upload_file_chunk(
        self, file_path: str, chunk_index: int, total_chunks: int, upload_uuid: str
    ) -> Tuple[bool, str]:
        """
        Upload a file chunk to the API.

        Args:
            file_path: Path to the file to upload
            chunk_index: Index of the current chunk (0-based)
            total_chunks: Total number of chunks
            upload_uuid: Unique identifier for this upload

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            chunk_start = chunk_index * CHUNK_SIZE
            chunk_end = min(chunk_start + CHUNK_SIZE, os.path.getsize(file_path))

            with open(file_path, "rb") as f:
                f.seek(chunk_start)
                chunk_data = f.read(chunk_end - chunk_start)

            # Prepare multipart form data
            files = {
                "chunk": (
                    f"chunk_{chunk_index}",
                    chunk_data,
                    "application/octet-stream",
                )
            }
            data = {
                "upload_uuid": upload_uuid,
                "chunk_index": str(chunk_index),
                "total_chunks": str(total_chunks),
            }

            # Remove Content-Type header for multipart data
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            response = self._make_request(
                "POST",
                "/api/v1/records/upload/chunk",
                files=files,
                data=data,
                headers=headers,
            )

            if response.status_code == 200:
                return True, f"Chunk {chunk_index + 1} uploaded successfully"
            else:
                error_msg = response.json().get("detail", "Chunk upload failed")
                return False, error_msg

        except Exception as e:
            return False, f"Chunk upload error: {str(e)}"

    def finalize_record_upload(
        self,
        upload_id: str,
        recipe_name: str,
        contributor_name: str,
        transcribed_text: str,
        language: str = "telugu",
        recipe_instructions: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, str]:
        """
        Finalize the record upload after all chunks are uploaded.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        try:
            # Prepare form data for record creation
            form_data = {
                "upload_uuid": upload_id,
                "recipe_name": recipe_name,
                "contributor_name": contributor_name,
                "transcribed_text": transcribed_text,
                "language": language,
            }

            if recipe_instructions:
                form_data["recipe_instructions"] = recipe_instructions

            if metadata:
                # Add metadata fields
                if "total_chunks" in metadata:
                    form_data["total_chunks"] = str(metadata["total_chunks"])

                # Add other metadata as needed
                for key, value in metadata.items():
                    if key not in form_data and value is not None:
                        form_data[key] = str(value)

            # Remove Content-Type header for form data
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            response = self._make_request(
                "POST", "/api/v1/records/upload", data=form_data, headers=headers
            )

            if response.status_code == 200:
                return True, "Record uploaded successfully!"
            else:
                error_msg = response.json().get("detail", "Record upload failed")
                return False, error_msg

        except Exception as e:
            return False, f"Record upload error: {str(e)}"

    def get_categories(self) -> Tuple[bool, Optional[list]]:
        """
        Get available categories for recipes.

        Returns:
            Tuple[bool, Optional[list]]: (success, categories)
        """
        try:
            response = self._make_request("GET", "/api/v1/categories")

            if response.status_code == 200:
                return True, response.json()
            else:
                return False, None

        except Exception as e:
            st.error(f"Failed to get categories: {str(e)}")
            return False, None

    def logout(self) -> None:
        """Logout user by clearing token."""
        self.token = None
