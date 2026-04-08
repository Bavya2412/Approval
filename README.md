# Human-in-the-Loop Content Moderation System

This project implements a robust content moderation pipeline using FastAPI and LangGraph. It features an automated workflow that validates, sanitizes, and classifies content, with a "Human-in-the-Loop" (HITL) step for flagged items.

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Pip

### 1. Installation

Navigate to the backend directory and install the required dependencies:

```bash
cd backend
pip install -r requirements.txt
```

### 2. Running the Backend Server

Start the FastAPI server using Uvicorn:

```bash
python -m uvicorn main:app --reload --port 8002
```

- **API Base URL**: `http://localhost:8002`
- **Interactive Docs (Swagger)**: `http://localhost:8002/docs`
- **Alternative Docs (ReDoc)**: `http://localhost:8002/redoc`

### 3. Running Tests

To ensure the moderation logic and LangGraph workflow are functioning correctly, run the provided test suite:

```bash
cd backend
python -m pytest
```

## 🏗️ Project Structure

- `backend/main.py`: Application entry point and router registration.
- `backend/workflow/`: LangGraph workflow definition and state management.
- `backend/nodes/`: Individual processing steps (Sanitize, Classify, Human Review).
- `backend/api/`: FastAPI routes and schemas.
- `backend/tests/`: Unit and integration tests.

## 🛠️ Key Features

- **Automated Validation**: Checks for empty or invalid input.
- **Content Sanitization**: Strips HTML and unsafe characters.
- **Intelligent Classification**: Detects banned keywords and patterns.
- **Stateful Workflow**: Uses LangGraph to manage the moderation state.
- **Human-in-the-Loop**: Routes borderline or flagged content to an approval queue.
- **Audit Logging**: Tracks all decisions for transparency.
