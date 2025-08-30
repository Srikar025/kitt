# 🎙️ Kitchen Talk Recorder

A Streamlit application for recording and uploading Telugu recipe narrations to the Swecha Corpus database. This app allows users to record traditional recipes in Telugu and contribute to preserving cultural knowledge.

## 📋 Table of Contents

- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Usage Guide](#usage-guide)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## ✨ Features

- **🔐 Phone-based Authentication**: Login/Signup using phone number and OTP
- **🎙️ Audio Recording**: Record recipes directly in the browser
- **📁 File Upload**: Upload pre-recorded audio files
- **🔤 Live Transcription**: Real-time speech-to-text conversion
- **📝 Text Editing**: Edit and refine transcriptions
- **☁️ Cloud Storage**: Secure upload to Swecha Corpus backend
- **🌐 Multi-language Support**: Focus on Telugu language preservation
- **📱 Responsive Design**: Works on desktop and mobile devices

## 🛠️ Prerequisites

- **Python 3.8+**
- **Anaconda/Miniconda** (recommended)
- **Internet connection** (for API access)
- **Microphone** (for audio recording)
- **Modern web browser** with microphone permissions

## 🚀 Installation

### 1. Clone or Download the Repository

```bash
# If using git
git clone <repository-url>
cd kitchentalk-rec

# Or download and extract the ZIP file
```

### 2. Create Python Environment

```bash
# Using conda (recommended)
conda create -n kitchentalk python=3.9
conda activate kitchentalk

# Or using venv
python -m venv kitchentalk
# Windows:
kitchentalk\Scripts\activate
# Linux/Mac:
source kitchentalk/bin/activate
```

### 3. Install Dependencies

```bash
pip install streamlit requests python-dotenv
```

### 4. Install Additional Audio Dependencies (Optional)

```bash
# For advanced audio processing
pip install pydub librosa
```

## ⚙️ Configuration

### 1. Create Environment File

Create a `.env` file in the project root:

```bash
# .env
API_BASE_URL=https://api.corpus.swecha.org
VERIFY_SSL=true
```

### 2. Configure Settings (Optional)

Edit `config/settings.py` to customize:

```python
# File upload settings
CHUNK_SIZE = 1024 * 1024  # 1MB chunks
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB max
SUPPORTED_AUDIO_FORMATS = ["mp3", "wav", "m4a", "flac"]

# API settings
API_BASE_URL = "https://api.corpus.swecha.org"
```

## 🏃‍♂️ Running the Application

### 1. Start the App

```bash
# Navigate to project directory
cd C:\Users\jaide\OneDrive\Desktop\kitchentalk-rec

# Activate environment
conda activate kitchentalk

# Run the app
streamlit run app.py
```

### 2. Access the App

Open your browser and go to:
- **Local URL**: http://localhost:8501
- **Network URL**: http://192.168.x.x:8501 (shown in terminal)

### 3. First Time Setup

1. **Check Connection**: Look for "✅ Connected to Swecha API" message
2. **Create Account**: Click "Sign Up" tab and register with your phone number
3. **Verify OTP**: Enter the OTP received via SMS
4. **Start Recording**: Begin recording your Telugu recipes!

## 🌐 API Endpoints

The app integrates with the following Swecha Corpus API endpoints:

### Authentication Endpoints

```http
POST /api/v1/auth/signup/send-otp
POST /api/v1/auth/signup/verify-otp
POST /api/v1/auth/login/send-otp
POST /api/v1/auth/login/verify-otp
GET  /api/v1/auth/me
```

### Upload Endpoints

```http
POST /api/v1/records/upload/chunk
POST /api/v1/records/upload
GET  /api/v1/categories
```

### Health Check

```http
GET /health
```

### Example API Usage

#### 1. Send OTP for Signup
```bash
curl -X POST "https://api.corpus.swecha.org/api/v1/auth/signup/send-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "+919876543210"}'
```

#### 2. Verify OTP and Create Account
```bash
curl -X POST "https://api.corpus.swecha.org/api/v1/auth/signup/verify-otp" \
  -H "Content-Type: application/json" \
  -d '{
    "phone_number": "+919876543210",
    "otp_code": "123456",
    "name": "Your Name",
    "password": "your_password",
    "has_given_consent": true
  }'
```

#### 3. Get User Profile
```bash
curl -X GET "https://api.corpus.swecha.org/api/v1/auth/me" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

#### 4. Upload File Chunk
```bash
curl -X POST "https://api.corpus.swecha.org/api/v1/records/upload/chunk" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -F "chunk=@audio_chunk.bin" \
  -F "upload_uuid=unique-upload-id" \
  -F "chunk_index=0" \
  -F "total_chunks=5" \
  -F "filename=recipe.mp3"
```

## 📖 Usage Guide

### 1. Authentication

**Sign Up (New Users):**
1. Click "Sign Up" tab
2. Enter your phone number (with country code: +91xxxxxxxxxx)
3. Click "Send OTP"
4. Enter the 6-digit OTP received via SMS
5. Fill in your name and create a password
6. Check the consent checkbox
7. Click "Create Account"

**Login (Existing Users):**
1. Click "Login" tab
2. Enter your registered phone number
3. Click "Send OTP" 
4. Enter the received OTP
5. Click "Verify OTP"

### 2. Recording Recipes

**Live Recording:**
1. Click "🎙️ Start Recording"
2. Allow microphone permissions
3. Speak your recipe in Telugu
4. Click "⏹️ Stop Recording"
5. Review the transcription
6. Edit text if needed
7. Fill in recipe details
8. Click "Upload Recording"

**File Upload:**
1. Click "📁 Upload Audio File"
2. Select your audio file (MP3, WAV, M4A, FLAC)
3. Wait for file processing
4. Review/edit the transcription
5. Fill in recipe details
6. Click "Upload Recording"

### 3. Recipe Information

Fill in these details for each recipe:
- **Recipe Name**: Name of the dish in Telugu/English
- **Contributor Name**: Your name or the original contributor
- **Transcribed Text**: Telugu text of the recipe narration
- **Recipe Instructions**: Optional step-by-step instructions
- **Language**: Select "Telugu" (default)

## 🔧 Troubleshooting

### Common Issues

#### ❌ "Cannot connect to Swecha API server"
**Solution:**
```bash
# Test API connectivity
curl https://api.corpus.swecha.org/health

# Check your internet connection
ping google.com

# Verify .env file settings
cat .env
```

#### ❌ "OTP not received"
**Possible causes:**
- Wrong phone number format (use +91xxxxxxxxxx)
- SMS delivery delays
- Phone number already registered (try login instead)

#### ❌ "Microphone not working"
**Solution:**
1. Check browser permissions (click lock icon in address bar)
2. Allow microphone access for localhost:8501
3. Try a different browser (Chrome recommended)
4. Check system microphone settings

#### ❌ "File upload failed"
**Solution:**
```bash
# Check file size (must be < 100MB)
ls -lh your_audio_file.mp3

# Check file format (must be MP3, WAV, M4A, or FLAC)
file your_audio_file.mp3

# Try uploading a smaller file first
```

#### ❌ "AttributeError" or "Session state" errors
**Solution:**
```bash
# Clear browser cache and cookies for localhost:8501
# Or try incognito/private browsing mode

# Restart the application
Ctrl+C  # Stop the app
streamlit run app.py  # Start again
```

### Debug Mode

Run with debug logging:
```bash
streamlit run app.py --logger.level=debug
```

### Environment Reset

```bash
# Clean restart
conda deactivate
conda activate kitchentalk
streamlit run app.py
```

## 🧪 Testing

### Test API Connection
```bash
python -c "
from utils.api_client import SwechaAPIClient
client = SwechaAPIClient()
success, message = client.check_health()
print(f'API Status: {success} - {message}')
"
```

### Test Phone Number Format
Use these formats for testing:
- ✅ **Correct**: `+919876543210`
- ❌ **Wrong**: `9876543210`, `91-9876543210`, `+91 9876543210`

## 🤝 Contributing

### Development Setup

1. **Fork the repository**
2. **Create a feature branch**
3. **Make your changes**
4. **Test thoroughly**
5. **Submit a pull request**

### Code Structure

```
kitchentalk-rec/
├── app.py                 # Main entry point
├── hack4.py              # Core application logic
├── config/
│   └── settings.py       # Configuration settings
├── utils/
│   ├── api_client.py     # Swecha API integration
│   └── helpers.py        # Utility functions
├── .env                  # Environment variables
└── README.md            # This file
```

### Adding New Features

1. **Authentication**: Modify `utils/api_client.py`
2. **UI Components**: Update `hack4.py`
3. **Settings**: Change `config/settings.py`
4. **Utilities**: Add to `utils/helpers.py`

## 📄 License

This project is developed for the Swecha Corpus initiative to preserve Telugu language and cultural knowledge.

## 🆘 Support

### Get Help
- **GitHub Issues**: Report bugs and request features
- **Swecha Community**: Join the Telugu language preservation community
- **Email Support**: Contact the development team

### Documentation
- **Streamlit Docs**: https://docs.streamlit.io/
- **Swecha Corpus**: https://swecha.org/
- **Python Audio**: https://python-sounddevice.readthedocs.io/

---

**Happy Recording! 🎙️ Let's preserve Telugu culinary traditions together!**
