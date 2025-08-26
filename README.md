# 🍳 Kitchen Talk Recorder

A Streamlit application for recording and transcribing Telugu cooking recipes using AI-powered speech recognition and summarization.

## ✨ Features

- **🎤 Audio Upload**: Support for multiple audio formats (WAV, MP3, M4A, FLAC)
- **🗣️ Telugu Transcription**: Powered by Hugging Face Whisper models optimized for Telugu language
- **📝 AI Summarization**: Automatic recipe summarization using Google Gemini AI
- **🔄 Fallback Processing**: Multiple transcription methods for better reliability
- **💾 Data Export**: Save transcriptions and metadata to CSV format
- **🎨 User-Friendly UI**: Clean, intuitive interface with progress tracking

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Get API Keys

- **Hugging Face API Key** (Required):
  - Visit [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
  - Create a new token
  - Copy the token (starts with `hf_`)

- **Google Gemini API Key** (Optional, for enhanced features):
  - Visit [makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)
  - Create a new API key
  - Copy the key

### 3. Run the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`

## 📱 How to Use

### Step 1: Configure API Keys
1. Enter your Hugging Face API key in the sidebar
2. (Optional) Enter your Gemini API key for enhanced features

### Step 2: Upload Audio
1. Click "Choose an audio file" 
2. Select your Telugu recipe recording
3. Supported formats: WAV, MP3, M4A, FLAC

### Step 3: Process Audio
1. The app will automatically transcribe your audio
2. If Gemini is available, it will enhance the transcription
3. A summary will be generated automatically

### Step 4: Review & Submit
1. Review the transcription and summary
2. Fill in recipe metadata (name, category, etc.)
3. Click "Submit Recipe Data" to save

## 🔧 Technical Details

### Transcription Models
- **Primary**: OpenAI Whisper Large V3 (optimized for Telugu)
- **Fallback**: OpenAI Whisper Base (if primary fails)
- **Language**: Automatically detects and processes Telugu (`te`)

### AI Enhancement
- **Gemini 2.0 Flash**: For transcription cleanup and summarization
- **Fallback**: Simple text processing if Gemini unavailable

### Error Handling
- Automatic fallback to alternative models
- Clear error messages and troubleshooting tips
- Progress tracking throughout the process

## 📁 File Structure

```
kitchen-talk-recorder/
├── app.py                 # Main application
├── requirements.txt       # Python dependencies
├── test_setup.py         # Setup verification script
├── data/                 # Data storage
│   └── recordings/       # Uploaded audio files
└── utils/                # Utility functions
```

## 🐛 Troubleshooting

### Common Issues

1. **"Invalid API key format"**
   - Ensure your Hugging Face API key starts with `hf_`
   - Get a new key from [huggingface.co](https://huggingface.co)

2. **Transcription fails**
   - Check your internet connection
   - Verify API key is valid
   - Try with a different audio file
   - Ensure clear Telugu speech

3. **Poor transcription quality**
   - Speak clearly in Telugu
   - Reduce background noise
   - Use good quality audio
   - Avoid rapid speech

### Testing Setup

Run the test script to verify your installation:

```bash
python test_setup.py
```

## 🌟 Tips for Better Results

- **Audio Quality**: Use clear, high-quality recordings
- **Language**: Speak in standard Telugu
- **Environment**: Minimize background noise
- **Pacing**: Speak at normal speed, not too fast
- **Content**: Focus on recipe ingredients and steps

## 📊 Supported Audio Formats

- **WAV**: Best quality, larger file size
- **MP3**: Good balance of quality and size
- **M4A**: Apple devices, good compression
- **FLAC**: Lossless compression

## 🤝 Contributing

Feel free to contribute improvements:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Hugging Face**: For providing the Whisper models
- **Google**: For Gemini AI capabilities
- **Streamlit**: For the amazing web app framework
- **Telugu Community**: For preserving cooking traditions

---

**Happy Cooking! 🍳✨**
