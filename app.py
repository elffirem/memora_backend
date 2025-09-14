from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid
import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://notesuser:notespass@localhost:5432/notesdb')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
CORS(app)

# Configure Gemini AI
genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-1.5-flash')

# Models
class Note(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, nullable=True)  # YENİ ALAN
    user_id = db.Column(db.String(200), nullable=False)
    is_pinned = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'summary': self.summary,  # YENİ ALAN
            'user_id': self.user_id,
            'is_pinned': self.is_pinned,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

# Routes
@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Notes API is running'})

@app.route('/notes', methods=['GET'])
def get_notes():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    notes = Note.query.filter_by(user_id=user_id).order_by(Note.updated_at.desc()).all()
    return jsonify([note.to_dict() for note in notes])

@app.route('/notes', methods=['POST'])
def create_note():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    data = request.get_json()
    if not data or not data.get('title') or not data.get('content'):
        return jsonify({'error': 'Title and content are required'}), 400
    
    note = Note(
        title=data['title'],
        content=data['content'],
        user_id=user_id,
        is_pinned=data.get('is_pinned', False)
        # summary will be None by default
    )
    
    db.session.add(note)
    db.session.commit()
    
    return jsonify(note.to_dict()), 201

@app.route('/notes/<note_id>', methods=['PUT'])
def update_note(note_id):
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    note = Note.query.filter_by(id=note_id, user_id=user_id).first()
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    
    data = request.get_json()
    if not data or not data.get('title') or not data.get('content'):
        return jsonify({'error': 'Title and content are required'}), 400
    
    note.title = data['title']
    note.content = data['content']
    note.is_pinned = data.get('is_pinned', note.is_pinned)
    note.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify(note.to_dict())

@app.route('/notes/<note_id>', methods=['DELETE'])
def delete_note(note_id):
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    note = Note.query.filter_by(id=note_id, user_id=user_id).first()
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    
    db.session.delete(note)
    db.session.commit()
    
    return jsonify({'message': 'Note deleted successfully'})

@app.route('/notes/<note_id>/toggle-pin', methods=['PATCH'])
def toggle_pin_note(note_id):
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    note = Note.query.filter_by(id=note_id, user_id=user_id).first()
    if not note:
        return jsonify({'error': 'Note not found'}), 404
    
    note.is_pinned = not note.is_pinned
    note.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    return jsonify(note.to_dict())

@app.route('/notes/search', methods=['GET'])
def search_notes():
    user_id = request.headers.get('X-User-ID')
    if not user_id:
        return jsonify({'error': 'User ID required'}), 401
    
    query = request.args.get('q', '')
    if not query:
        return jsonify({'error': 'Search query required'}), 400
    
    notes = Note.query.filter(
        Note.user_id == user_id,
        db.or_(
            Note.title.ilike(f'%{query}%'),
            Note.content.ilike(f'%{query}%')
        )
    ).order_by(Note.updated_at.desc()).all()
    
    return jsonify([note.to_dict() for note in notes])

@app.route('/notes/<note_id>/summarize', methods=['POST'])
def summarize_note(note_id):
    user_id = request.headers.get('X-User-ID')
    print(f"🔍 Summarize request - Note ID: {note_id}, User ID: {user_id}")
    
    if not user_id:
        print("❌ No User ID provided in request")
        return jsonify({'error': 'User ID required'}), 401
    
    note = Note.query.filter_by(id=note_id, user_id=user_id).first()
    if not note:
        print(f"❌ Note not found - Note ID: {note_id}, User ID: {user_id}")
        return jsonify({'error': 'Note not found'}), 404
    
    # Check if note has content to summarize
    if not note.content or note.content.strip() == '':
        return jsonify({'error': 'Note has no content to summarize'}), 400
    
    try:
        print(f"🤖 Starting summarization for note {note_id}")
        print(f"📝 Note content: {note.content[:100]}...")
        
        # Check if Gemini API key is configured
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key or api_key == 'your_gemini_api_key_here':
            print("❌ Gemini API key not configured!")
            return jsonify({'error': 'Gemini API key not configured'}), 500
        
        print(f"🔑 API key configured: {api_key[:10]}...")
        
        # Generate summary using Gemini AI
        prompt = f"Bu notu 2-3 cümleyle özetle: {note.content}"
        print(f"🎯 Prompt: {prompt[:50]}...")
        
        response = model.generate_content(prompt)
        print(f"✅ Gemini response received")
        
        if not response.text:
            print("❌ Empty response from Gemini")
            return jsonify({'error': 'Empty response from AI'}), 500
            
        summary = response.text.strip()
        print(f"📄 Summary: {summary}")
        
        # Update note with summary
        note.summary = summary
        note.updated_at = datetime.utcnow()
        db.session.commit()
        
        print(f"💾 Note updated successfully")
        
        return jsonify(note.to_dict()), 200
        
    except Exception as e:
        print(f"❌ Summarization error: {str(e)}")
        print(f"❌ Error type: {type(e)}")
        db.session.rollback()
        return jsonify({'error': f'Failed to summarize note: {str(e)}'}), 500

if __name__ == '__main__':
    with app.app_context():
        # Drop all tables and recreate them
        print("🔄 Recreating database tables...")
        db.drop_all()
        db.create_all()
        print("✅ Database tables created successfully!")
    app.run(host='0.0.0.0', port=8000, debug=True)
