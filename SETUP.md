# Kitchen Talk Recorder - Setup Guide

## Quick Start (Test Mode)

The app can run in test mode without a backend API server:

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the app**:
   ```bash
   streamlit run hack4.py
   ```

3. **Use test mode**: 
   - When the API server is not available, the app automatically switches to test mode
   - You can login with any phone number and any 6-digit OTP
   - All features work, but no data is actually sent to a server

## API Server Setup

To use with a real backend API server:

### Option 1: Local Development Server

1. **Update `.env` file**:
   ```
   API_BASE_URL=http://localhost:8000
   DEBUG=True
   ```

2. **Start your API server** (example with FastAPI):
   ```bash
   uvicorn main:app --reload --port 8000
   ```

### Option 2: Production Server

1. **Update `.env` file**:
   ```
   API_BASE_URL=https://your-api-domain.com
   DEBUG=False
   ```

## Required API Endpoints

Based on the OpenAPI spec you provided, implement these endpoints:

### Authentication
- `POST /api/v1/auth/login` - Login with username/password
- `POST /api/v1/auth/login/send-otp` - Send OTP for phone login
- `POST /api/v1/auth/login/verify-otp` - Verify OTP for phone login
- `POST /api/v1/auth/signup/send-otp` - Send OTP for phone signup
- `POST /api/v1/auth/signup/verify-otp` - Verify OTP and create account
- `GET /api/v1/auth/me` - Get current user profile
- `GET /health` - Health check endpoint

### File Upload (Custom Endpoints - You Need to Implement)
- `POST /api/v1/upload/chunk` - Upload file chunks
- `POST /api/v1/records/finalize` - Finalize record creation

## Example Backend Implementation

See `backend_example.py` for a basic FastAPI implementation of the required endpoints.

## Features

- 📱 **Phone-based authentication** with OTP
- 🎙️ **Live microphone recording** with streamlit-webrtc
- 📁 **File upload support** for audio files
- 🌐 **Browser recording** with HTML5 audio recorder
- 📝 **Transcription editing** 
- 🔧 **Test mode** for offline development
- 🚀 **Chunked file uploads** for large audio files

## Troubleshooting

### "API server not available" message
- Check if your API server is running
- Verify the `API_BASE_URL` in `.env` file
- The app will automatically switch to test mode if the server is unreachable

### webrtc issues
- Install streamlit-webrtc: `pip install streamlit-webrtc`
- Allow microphone access in your browser
- Use HTTPS in production for microphone access

### File upload errors
- Check file size limits (default: 100MB)
- Ensure supported formats: wav, mp3, m4a, flac, webm

## Environment Variables

- `API_BASE_URL` - Base URL of your API server
- `DEBUG` - Enable debug mode (True/False)
- `TEMP_DIR` - Custom temporary directory (optional)
