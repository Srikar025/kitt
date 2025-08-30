"""
API client for Swecha Corpus backend integration.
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

        return self.session.request(method, url, **kwargs)

        # Add timeout if not specified
        if "timeout" not in kwargs:
            kwargs["timeout"] = 30

        try:
            response = self.session.request(method, url, **kwargs)
            return response
        except requests.exceptions.ConnectionError:
            error_msg = f"Cannot connect to API server at {self.base_url}. Please check if the server is running."
            st.error(error_msg)
            raise requests.exceptions.ConnectionError(error_msg)
        except requests.exceptions.Timeout:
            error_msg = f"Request timed out. API server at {self.base_url} may be slow or unresponsive."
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
        if self.test_mode:
            self.token = "test_token_123"
            return True, "Login successful (test mode)"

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
        if self.test_mode:
            return True, "OTP sent successfully (test mode - use any 6 digits)"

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
        if self.test_mode:
            if len(otp) == 6:
                self.token = "test_token_123"
                return True, "Login successful (test mode)"
            else:
                return False, "OTP must be 6 digits"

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
        if self.test_mode:
            return True, "OTP sent successfully (test mode - use any 6 digits)"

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
        self, phone_number: str, otp: str, name: str, email: Optional[str] = None
    ) -> Tuple[bool, str]:
        """
        Verify OTP for phone signup and create account.

        Returns:
            Tuple[bool, str]: (success, message)
        """
        if self.test_mode:
            if len(otp) == 6 and name:
                self.token = "test_token_123"
                return True, "Account created successfully (test mode)"
            else:
                return False, "OTP must be 6 digits and name is required"

        try:
            data = {
                "phone_number": phone_number,
                "otp_code": otp,  # Use otp_code as per API spec
                "name": name,
                "password": "DefaultPassword123!",  # Required by API - should be user input
                "has_given_consent": True,  # Required by API
            }
            if email:
                data["email"] = email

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

    def get_user_profile(self) -> Optional[Dict[str, Any]]:
        """
        Get current user profile.

        Returns:
            Dict with user info or None if error
        """
        if self.test_mode:
            return {
                "id": "test_user_123",
                "name": "Test User",
                "phone": "+91XXXXXXXXXX",
                "email": "test@example.com",
            }

        try:
            response = self._make_request("GET", "/api/v1/auth/me")

            if response.status_code == 200:
                return response.json()
            else:
                return None

        except Exception as e:
            st.error(f"Failed to get user profile: {str(e)}")
            return None

    def get_categories(self) -> Optional[list]:
        """
        Get available categories.

        Returns:
            List of categories or None if error
        """
        if self.test_mode:
            return [
                {
                    "id": "test_category_123",
                    "name": "recipes",
                    "title": "Food Recipes",
                    "description": "Traditional Telugu food recipes",
                }
            ]

        try:
            response = self._make_request("GET", "/api/v1/categories/")

            if response.status_code == 200:
                return response.json()
            else:
                return None

        except Exception as e:
            st.error(f"Failed to get categories: {str(e)}")
            return None

    def upload_file_chunk(
        self, file_path: str, chunk_index: int, total_chunks: int, upload_id: str
    ) -> Tuple[bool, str]:
        """
        Upload a file chunk.
        Note: This endpoint may not exist in the current API.
        You'll need to implement this on your backend.

        Args:
            file_path: Path to the file to upload
            chunk_index: Index of current chunk (0-based)
            total_chunks: Total number of chunks
            upload_id: Unique upload identifier

        Returns:
            Tuple[bool, str]: (success, message)
        """
        if self.test_mode:
            import time

            time.sleep(0.1)  # Simulate upload time
            return True, f"Chunk {chunk_index + 1}/{total_chunks} uploaded (test mode)"

        try:
            # Read file chunk
            with open(file_path, "rb") as f:
                f.seek(chunk_index * CHUNK_SIZE)
                chunk_data = f.read(CHUNK_SIZE)

            # Get original filename
            filename = os.path.basename(file_path)

            # Prepare multipart form data according to Swecha API spec
            files = {"chunk": (filename, chunk_data, "application/octet-stream")}

            data = {
                "filename": filename,
                "chunk_index": str(chunk_index),
                "total_chunks": str(total_chunks),
                "upload_uuid": upload_id,
            }

            # Remove Content-Type header for multipart upload
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            # Use correct Swecha API endpoint
            response = self._make_request(
                "POST",
                "/api/v1/records/upload/chunk",
                files=files,
                data=data,
                headers=headers,
            )

            if response.status_code == 200:
                return True, "Chunk uploaded successfully"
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
        recipe_instructions: Optional[str] = None,
        language: str = "telugu",
        metadata: Optional[Dict] = None,
    ) -> Tuple[bool, str]:
        """
        Finalize record upload and create database entry.
        Note: This endpoint may not exist in the current API.
        You'll need to implement this on your backend.

        Args:
            upload_id: Unique upload identifier
            recipe_name: Name of the recipe
            contributor_name: Name of the contributor
            transcribed_text: Transcribed text from audio
            recipe_instructions: Optional cooking instructions
            language: Language of the recording
            metadata: Additional metadata

        Returns:
            Tuple[bool, str]: (success, message)
        """
        if self.test_mode:
            return (
                True,
                f"Recipe '{recipe_name}' recorded successfully (test mode)! Thank you for your contribution.",
            )

        try:
            # Get user profile to get user_id
            user_profile = self.get_user_profile()
            if not user_profile:
                return False, "Unable to get user profile"

            # Get categories to use a real category ID
            categories = self.get_categories()
            category_id = "00000000-0000-0000-0000-000000000001"  # Default fallback
            if categories and len(categories) > 0:
                category_id = categories[0]["id"]

            # Prepare data according to Swecha API spec
            data = {
                "title": recipe_name,
                "description": f"Recipe by {contributor_name}\n\nTranscription: {transcribed_text}\n\nInstructions: {recipe_instructions or 'Not provided'}",
                "category_id": category_id,
                "user_id": user_profile["id"],
                "media_type": "audio",
                "upload_uuid": upload_id,
                "filename": "recipe_audio.wav",  # Default filename
                "total_chunks": str(metadata.get("total_chunks", 1))
                if metadata
                else "1",
                "latitude": None,
                "longitude": None,
                "release_rights": "creator",  # User is the creator
                "language": language,
                "use_uid_filename": False,
            }

            # Use form data as specified in the OpenAPI spec
            response = self._make_request(
                "POST",
                "/api/v1/records/upload",
                data=data,
                headers={"Authorization": f"Bearer {self.token}"},
            )

            if response.status_code == 201:
                return True, "Record created successfully"
            else:
                error_detail = response.json().get("detail", "Failed to create record")
                return False, f"Failed to create record: {error_detail}"

        except Exception as e:
            return False, f"Record creation error: {str(e)}"

    def logout(self):
        """Logout user and clear token."""
        self.token = None
        self.session.close()
        self.session = requests.Session()

    def is_authenticated(self) -> bool:
        """Check if user is authenticated."""
        return self.token is not None
