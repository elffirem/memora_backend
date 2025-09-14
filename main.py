from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
import uuid
import firebase_admin
from firebase_admin import credentials, auth
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize Firebase Admin SDK (temporarily disabled)
# cred = credentials.Certificate("path/to/your/firebase-admin-sdk.json")
# firebase_admin.initialize_app(cred)

app = FastAPI(
    title="Professional Notes API",
    description="A clean and professional notes API with Firebase authentication",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Pydantic models
class NoteCreate(BaseModel):
    title: str
    content: str

class NoteUpdate(BaseModel):
    title: str
    content: str

class NoteResponse(BaseModel):
    id: str
    title: str
    content: str
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    user_id: str

class ErrorResponse(BaseModel):
    detail: str

# In-memory storage (replace with actual database in production)
notes_storage = {}

# Authentication dependency
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        # Verify the Firebase ID token
        decoded_token = auth.verify_id_token(credentials.credentials)
        return decoded_token['uid']
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Helper functions
def create_note_response(note_data: dict) -> NoteResponse:
    return NoteResponse(**note_data)

def get_user_notes(user_id: str) -> List[dict]:
    user_notes = []
    for note_id, note_data in notes_storage.items():
        if note_data['user_id'] == user_id:
            user_notes.append(note_data)
    
    # Sort: pinned notes first, then by updated date
    user_notes.sort(key=lambda x: (not x['is_pinned'], x['updated_at']), reverse=True)
    return user_notes

# API Routes

@app.get("/")
async def root():
    return {"message": "Professional Notes API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

@app.get("/notes", response_model=List[NoteResponse])
async def get_notes(current_user: str = Depends(get_current_user)):
    """Get all notes for the authenticated user"""
    try:
        user_notes = get_user_notes(current_user)
        return [create_note_response(note) for note in user_notes]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve notes"
        )

@app.post("/notes", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(
    note: NoteCreate,
    current_user: str = Depends(get_current_user)
):
    """Create a new note for the authenticated user"""
    try:
        note_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        note_data = {
            "id": note_id,
            "title": note.title,
            "content": note.content,
            "is_pinned": False,
            "created_at": now,
            "updated_at": now,
            "user_id": current_user
        }
        
        notes_storage[note_id] = note_data
        return create_note_response(note_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create note"
        )

@app.get("/notes/{note_id}", response_model=NoteResponse)
async def get_note(
    note_id: str,
    current_user: str = Depends(get_current_user)
):
    """Get a specific note by ID"""
    if note_id not in notes_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    note_data = notes_storage[note_id]
    
    if note_data['user_id'] != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this note"
        )
    
    return create_note_response(note_data)

@app.put("/notes/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: str,
    note: NoteUpdate,
    current_user: str = Depends(get_current_user)
):
    """Update a specific note"""
    if note_id not in notes_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    note_data = notes_storage[note_id]
    
    if note_data['user_id'] != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this note"
        )
    
    try:
        # Update note data
        note_data['title'] = note.title
        note_data['content'] = note.content
        note_data['updated_at'] = datetime.utcnow()
        
        notes_storage[note_id] = note_data
        return create_note_response(note_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update note"
        )

@app.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: str,
    current_user: str = Depends(get_current_user)
):
    """Delete a specific note"""
    if note_id not in notes_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    note_data = notes_storage[note_id]
    
    if note_data['user_id'] != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this note"
        )
    
    try:
        del notes_storage[note_id]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete note"
        )

@app.patch("/notes/{note_id}/toggle-pin", response_model=NoteResponse)
async def toggle_pin_note(
    note_id: str,
    current_user: str = Depends(get_current_user)
):
    """Toggle the pin status of a note"""
    if note_id not in notes_storage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    note_data = notes_storage[note_id]
    
    if note_data['user_id'] != current_user:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to modify this note"
        )
    
    try:
        # Toggle pin status
        note_data['is_pinned'] = not note_data['is_pinned']
        note_data['updated_at'] = datetime.utcnow()
        
        notes_storage[note_id] = note_data
        return create_note_response(note_data)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to toggle pin status"
        )

@app.get("/notes/search/{query}", response_model=List[NoteResponse])
async def search_notes(
    query: str,
    current_user: str = Depends(get_current_user)
):
    """Search notes by title and content"""
    try:
        user_notes = get_user_notes(current_user)
        
        if not query.strip():
            return [create_note_response(note) for note in user_notes]
        
        query_lower = query.lower()
        filtered_notes = []
        
        for note in user_notes:
            if (query_lower in note['title'].lower() or 
                query_lower in note['content'].lower()):
                filtered_notes.append(note)
        
        return [create_note_response(note) for note in filtered_notes]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search notes"
        )

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )



