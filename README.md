# MedGuide AI - AI-Powered Medical Assistant

MedGuide AI is an AI-powered healthcare assistant platform that combines **medical chatbot support**, **medical image analysis**, **voice interaction**, and **secure user authentication** into a responsive web-based application.

The project is designed to provide preliminary health guidance, symptom-based assistance, image-based analysis support, and accessible healthcare interaction through a modern web interface.

> **Disclaimer:** MedGuide AI is not a replacement for professional medical diagnosis or treatment. It is a learning-focused AI healthcare assistant prototype. Users should consult qualified healthcare professionals for medical decisions.

---

## Overview

MedGuide AI was developed as a multimodal healthcare assistant that allows users to interact with an AI medical assistant through text, image, and voice-based inputs.

The system includes a FastAPI backend, JWT-based authentication, PostgreSQL database support, static frontend pages, AI-powered chatbot logic, Hugging Face-based image analysis, Groq-powered language model integration, and voice input/output support.

The goal of this project is to demonstrate how artificial intelligence can support accessible digital healthcare services, especially for users who may need quick health information, symptom guidance, or preliminary image-based analysis.

---

## Key Features

* AI-powered medical chatbot
* Symptom-based health guidance
* Medical image upload and analysis
* Image classification using Hugging Face models
* OCR support for image-based text extraction
* Voice input support
* Text-to-speech response generation
* JWT-based authentication
* User signup and login
* PostgreSQL/Supabase database integration
* Chat history storage
* Uploaded image record storage
* Responsive frontend interface
* Medical disclaimer section
* FastAPI-based REST API backend

---

## Tech Stack

| Category         | Technology                 |
| ---------------- | -------------------------- |
| Backend          | Python, FastAPI            |
| Frontend         | HTML, CSS, JavaScript      |
| Authentication   | JWT                        |
| Database         | PostgreSQL / Supabase      |
| ORM              | SQLAlchemy Async           |
| AI Chat          | Groq API                   |
| Image Analysis   | Hugging Face Inference API |
| OCR              | Hugging Face / TrOCR       |
| Voice Processing | Whisper / gTTS             |
| API Testing      | Browser / FastAPI Docs     |
| Development Tool | VS Code                    |

---

## Project Structure

```text
medguide-ai/
│
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
│
├── backend/
│   ├── __init__.py
│   ├── app.py
│   ├── auth.py
│   ├── db.py
│   ├── chatbot_agent.py
│   ├── image_agent.py
│   ├── voice_agent.py
│   ├── requirements.txt
│   │
│   ├── models/
│   │   ├── biobert.py
│   │   ├── densenet.py
│   │   ├── efficientnet.py
│   │   ├── hf_image.py
│   │   └── yolov8.py
│   │
│   └── static/
│       ├── index.html
│       ├── login.html
│       ├── signup.html
│       ├── dashboard.html
│       ├── styles.css
│       ├── scripts.js
│       └── uploads/
│           └── .gitkeep
```

---

## Core Modules

### Authentication Module

Handles user signup, login, password hashing, and JWT token generation.

Main file:

```text
backend/auth.py
```

### Database Module

Defines database models and handles asynchronous PostgreSQL database connection.

Main file:

```text
backend/db.py
```

Main database tables:

* `users`
* `chats`
* `images`
* `voices`

### Chatbot Module

Processes user medical questions and generates AI-assisted responses using medical query filtering and language model integration.

Main file:

```text
backend/chatbot_agent.py
```

### Image Analysis Module

Allows authenticated users to upload medical images and receive AI-based classification results.

Main files:

```text
backend/image_agent.py
backend/models/hf_image.py
```

### Voice Module

Supports voice input transcription and text-to-speech response generation.

Main file:

```text
backend/voice_agent.py
```

---

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/itsrashedhasan/medguide-ai.git
cd medguide-ai
```

### 2. Create a Virtual Environment

For Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\activate
```

For Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a template.

```env
POSTGRES_URL=postgresql://username:password@host:5432/database
JWT_SECRET=your-secret-key
GROQ_API_KEY=your-groq-api-key
HF_API_TOKEN=your-huggingface-token
```

Never commit the real `.env` file to GitHub.

---

## Running the Project

Start the FastAPI server:

```bash
uvicorn backend.app:app --reload
```

Then open:

```text
http://127.0.0.1:8000/
```

FastAPI API documentation:

```text
http://127.0.0.1:8000/docs
```

---

## Main Pages

| Page                     | Description                 |
| ------------------------ | --------------------------- |
| `/static/index.html`     | Landing page                |
| `/static/signup.html`    | User registration page      |
| `/static/login.html`     | User login page             |
| `/static/dashboard.html` | Medical assistant dashboard |

---

## Main API Endpoints

| Endpoint             | Description                      |
| -------------------- | -------------------------------- |
| `/api/health`        | API health check                 |
| `/api/auth/signup`   | Register a new user              |
| `/api/auth/login`    | Login and receive JWT token      |
| `/api/chat`          | AI medical chatbot interaction   |
| `/api/analyze/image` | Upload and analyze medical image |
| `/api/chat/voice`    | Voice-based medical chat         |
| `/api/tts`           | Text-to-speech generation        |

---

## Current Status

This project is a functional AI healthcare assistant prototype. It includes backend APIs, authentication, database integration, chatbot logic, image analysis support, and a frontend interface.

Some features depend on external API keys and model configuration, including:

* Groq API
* Hugging Face API
* PostgreSQL / Supabase database
* Optional Whisper support

---

## Security and Privacy Notes

This project handles health-related user interaction, so security must be taken seriously before any real-world deployment.

Recommended security improvements:

* Use strong production-grade JWT secrets
* Rotate exposed API keys
* Keep `.env` private
* Add rate limiting
* Add input validation
* Add stricter role-based access control
* Add audit logging
* Encrypt sensitive records
* Add privacy policy and user consent flow
* Disable debug/reload mode in production

---

## Medical Disclaimer

MedGuide AI is designed for educational and prototype purposes only. It does not provide certified medical diagnosis, treatment, or emergency healthcare service.

Users should contact a licensed healthcare professional for medical advice. For emergencies, users should contact local emergency services immediately.

---

## Limitations

* AI responses may be inaccurate or incomplete
* Medical image analysis depends on selected model quality
* Voice processing may be slower on low-resource systems
* External API keys are required for full functionality
* Not certified for clinical use
* No production-grade compliance implementation yet
* No full doctor/patient dashboard separation yet
* No real hospital system integration

---

## Future Improvements

* Improve medical chatbot accuracy with better medical datasets
* Add full patient and doctor dashboards
* Add appointment scheduling
* Add prescription management
* Add chat history interface
* Add multiple chat sessions
* Add password recovery
* Add multilingual support improvements
* Add mobile application
* Add IoT-based health monitoring
* Add deployment with Docker
* Add cloud deployment configuration
* Add more robust clinical safety guardrails

---

## Author

**Rashedul Hasan Shohan**

---

## License

This project is licensed under the MIT License.
