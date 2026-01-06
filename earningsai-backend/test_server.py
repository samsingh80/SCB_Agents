#!/usr/bin/env python3
"""
Simple test server for local UI development
No HANA connection required - just for testing upload functionality
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import uuid
import hashlib
from datetime import datetime

app = Flask(__name__)
CORS(app)  # Enable CORS for local development

# Mock uploaded files storage (in-memory for testing)
uploaded_files = []

@app.route('/api/health_check', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "mode": "local_test"
    })

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload (mock version for local testing)"""
    try:
        if 'file' not in request.files:
            return jsonify({
                "success": False,
                "message": "No file provided"
            }), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({
                "success": False,
                "message": "No file selected"
            }), 400

        # Read file content
        file_content = file.read()
        filename = file.filename
        file_size = len(file_content)
        file_ext = os.path.splitext(filename)[1].lower()

        # Validate file type
        allowed_extensions = ['.pdf', '.xlsx', '.xls', '.docx', '.doc', '.txt']
        if file_ext not in allowed_extensions:
            return jsonify({
                "success": False,
                "message": f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            }), 400

        # Validate file size (20MB max)
        max_size = 20 * 1024 * 1024
        if file_size > max_size:
            return jsonify({
                "success": False,
                "message": "File too large. Maximum size is 20MB"
            }), 400

        # Generate mock document ID
        doc_id = str(uuid.uuid4())
        content_hash = hashlib.md5(file_content).hexdigest()
        upload_date = datetime.utcnow().isoformat()

        # Store in mock database (in-memory)
        uploaded_files.append({
            "doc_id": doc_id,
            "filename": filename,
            "file_type": file_ext.lstrip('.'),
            "file_size": file_size,
            "content_hash": content_hash,
            "upload_date": upload_date,
            "status": "uploaded"
        })

        print(f"[LOCAL TEST] File uploaded: {filename} ({file_size} bytes)")
        print(f"[LOCAL TEST] Document ID: {doc_id}")
        print(f"[LOCAL TEST] Total files uploaded: {len(uploaded_files)}")

        return jsonify({
            "success": True,
            "message": f"File '{filename}' uploaded successfully. Document processing will begin when you ask your first question.",
            "doc_id": doc_id,
            "filename": filename,
            "file_type": file_ext.lstrip('.'),
            "file_size": file_size,
            "status": "uploaded",
            "processing_status": "pending",
            "upload_date": upload_date
        })

    except Exception as e:
        print(f"[LOCAL TEST] Upload error: {str(e)}")
        return jsonify({
            "success": False,
            "message": f"Upload failed: {str(e)}"
        }), 500

@app.route('/api/documents', methods=['GET'])
def list_documents():
    """List all uploaded documents (mock)"""
    status_filter = request.args.get('status')

    filtered_docs = uploaded_files
    if status_filter:
        filtered_docs = [doc for doc in uploaded_files if doc['status'] == status_filter]

    return jsonify({
        "success": True,
        "count": len(filtered_docs),
        "documents": filtered_docs
    })

@app.route('/api/documents/<doc_id>', methods=['GET'])
def get_document(doc_id):
    """Get specific document info (mock)"""
    for doc in uploaded_files:
        if doc['doc_id'] == doc_id:
            return jsonify({
                "success": True,
                **doc
            })

    return jsonify({
        "success": False,
        "message": "Document not found"
    }), 404

@app.route('/api/chat', methods=['POST'])
def chat():
    """Mock chat endpoint"""
    data = request.json
    query = data.get('query', '')

    return jsonify({
        "response": f"[LOCAL TEST] Received query: {query}. This is a mock response for testing.",
        "uploaded_files_count": len(uploaded_files)
    })

if __name__ == '__main__':
    print("=" * 60)
    print("LOCAL TEST SERVER")
    print("=" * 60)
    print("Backend API: http://localhost:5001")
    print("Health Check: http://localhost:5001/api/health_check")
    print("Upload Endpoint: http://localhost:5001/api/upload")
    print("=" * 60)
    print("\nStarting server...")

    app.run(
        host='0.0.0.0',
        port=5001,
        debug=True,
        use_reloader=False  # Disable reloader to avoid double startup
    )
