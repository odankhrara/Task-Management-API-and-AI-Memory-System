# Task Management & AI Memory System

A full-stack application demonstrating modern web development with RESTful APIs and AI-powered conversational memory.

---

## 🎯 Project Overview

This project consists of two integrated systems:

1. **Task Management API** - A robust REST API for managing tasks with full CRUD operations
2. **AI Memory System** - An intelligent chatbot with multi-layered memory capabilities

Both systems share a MongoDB database, demonstrating efficient data architecture and separation of concerns.

---

## 🏗️ Architecture
```
Project/
├── Part1-Task-Management-API/     # Node.js + Express + MongoDB
│   ├── models/Task.js             # Mongoose schema
│   ├── routes/taskRoutes.js       # API endpoints
│   ├── server.js                  # Express server
│   └── package.json
│
└── Part2-AI-Memory-System/        # FastAPI + Ollama + MongoDB
    ├── main.py                    # Complete implementation
    └── .env                       # Configuration
```

---

## 📦 Part 1: Task Management API

### Technology Stack
- **Runtime:** Node.js
- **Framework:** Express.js
- **Database:** MongoDB Atlas
- **ODM:** Mongoose
- **Language:** JavaScript

### Features
- ✅ Full CRUD operations
- ✅ Data validation with meaningful error messages
- ✅ RESTful API design
- ✅ Automatic timestamps
- ✅ Field-level validation (enums, length limits, required fields)

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/tasks` | Create a new task |
| `GET` | `/api/tasks` | Retrieve all tasks (supports filtering) |
| `GET` | `/api/tasks/:id` | Get a specific task |
| `PUT` | `/api/tasks/:id` | Update a task |
| `DELETE` | `/api/tasks/:id` | Delete a task |

### Data Model
```javascript
{
  title: String (required, max 100 chars),
  description: String (optional),
  status: Enum ['pending', 'in-progress', 'completed'],
  priority: Enum ['low', 'medium', 'high'],
  dueDate: Date (required),
  category: Enum ['Work', 'Personal', 'Shopping', 'Health', 'Other'],
  createdAt: Date (auto),
  updatedAt: Date (auto)
}
```

### Setup & Installation
```bash
cd Part1-Task-Management-API

# Install dependencies
npm install

# Configure environment
echo "MONGODB_URI=your_mongodb_connection_string" > .env

# Start server
npm start
```

Server runs on `http://localhost:3000`

### Example Usage
```bash
# Create a task
curl -X POST http://localhost:3000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Project Review",
    "description": "Review Q4 project deliverables",
    "status": "pending",
    "priority": "high",
    "dueDate": "2025-10-30",
    "category": "Work"
  }'

# Get all tasks
curl http://localhost:3000/api/tasks

# Update a task
curl -X PUT http://localhost:3000/api/tasks/{id} \
  -H "Content-Type: application/json" \
  -d '{"status": "completed"}'
```

---

## 🧠 Part 2: AI Memory System

### Technology Stack
- **Framework:** FastAPI (Python)
- **Database:** MongoDB Atlas
- **LLM:** Ollama (phi3:mini)
- **Embeddings:** nomic-embed-text
- **Libraries:** NumPy, pymongo, requests

### Features
- ✅ **Multi-layered memory architecture**
- ✅ Short-term conversational context
- ✅ Long-term summarization (session & lifetime)
- ✅ Episodic memory with semantic retrieval
- ✅ Automatic summarization triggers
- ✅ Vector similarity search

### Memory Architecture

#### 1. Short-term Memory
- Maintains last N messages (configurable, default: 8)
- Provides immediate conversational context
- In-memory caching for performance

#### 2. Long-term Memory
- **Session Summaries:** Generated every M messages (default: 3)
- **Lifetime Summaries:** Condensed from multiple sessions
- Stored in MongoDB for persistence

#### 3. Episodic Memory
- Extracts key facts from conversations
- Stores with importance scores (0-1)
- 768-dimensional embeddings for semantic search
- Retrieved via cosine similarity

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send message with memory-enhanced responses |
| `GET` | `/api/memory/{user_id}` | View user's complete memory state |
| `GET` | `/api/aggregate/{user_id}` | Get usage statistics and summaries |

### Database Schema

#### Messages Collection
```javascript
{
  user_key: String,
  session_key: String,
  role: String ('user' | 'assistant'),
  content: String,
  created_at: Date
}
```

#### Summaries Collection
```javascript
{
  user_key: String,
  session_key: String (nullable),
  scope: String ('session' | 'user'),
  text: String,
  created_at: Date
}
```

#### Episodes Collection
```javascript
{
  user_key: String,
  session_key: String,
  fact: String,
  importance: Float (0-1),
  embedding: Array[Float] (768 dimensions),
  created_at: Date
}
```

### Setup & Installation
```bash
cd Part2-AI-Memory-System

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install fastapi uvicorn pymongo python-dotenv requests numpy

# Configure environment
cat > .env << 'EOF'
MONGODB_URI=your_mongodb_connection_string
OLLAMA_BASE_URL=http://localhost:11434
CHAT_MODEL=phi3:mini
EMBED_MODEL=nomic-embed-text
SHORT_TERM_N=8
SUMMARIZE_EVERY_USER_MSGS=3
TOP_K_EPISODES=5
EOF

# Install Ollama
# macOS: brew install ollama
# Linux: curl https://ollama.ai/install.sh | sh

# Start Ollama (separate terminal)
ollama serve

# Pull models (another terminal)
ollama pull phi3:mini
ollama pull nomic-embed-text

# Start FastAPI server
python main.py
```

Server runs on `http://localhost:8000`

### Example Usage
```bash
# Chat with memory
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user123",
    "session_id": "session1",
    "message": "I am a software engineer specializing in Python."
  }'

# View memory state
curl http://localhost:8000/api/memory/user123

# Get statistics
curl http://localhost:8000/api/aggregate/user123
```

### Response Format
```json
{
  "reply": "AI response text...",
  "used_short_term": [...],
  "used_long_term_summary": "Session context...",
  "used_episodic": ["fact1", "fact2", ...]
}
```

---

## 🔧 Key Implementation Details

### Part 1: Validation Strategy
- Mongoose schema-level validation
- Custom error messages for user feedback
- Enum constraints for status, priority, category
- Required field enforcement
- String length limits
- HTTP status codes (200, 201, 400, 404, 500)

### Part 2: Memory Logic

**Episode Extraction:**
```python
def get_embedding(text: str) -> List[float]:
    # Generates 768-dimensional embeddings using Ollama
    response = requests.post(f"{OLLAMA_BASE_URL}/api/embeddings", ...)
    return response.json()["embedding"]
```

**Similarity Calculation:**
```python
def cosine_similarity(a: List[float], b: List[float]) -> float:
    # Computes cosine similarity between vectors
    return dot(a, b) / (norm(a) * norm(b))
```

**Prompt Assembly:**
- System primer defining assistant behavior
- Long-term context (lifetime + session summaries)
- Short-term message window
- Retrieved episodic facts
- Current user message

**Summarization Trigger:**
- Activates every N user messages
- Generates concise bullet-point summaries
- Updates both session and lifetime summaries
- Stores in MongoDB for persistence

---

## 📊 Performance Considerations

### Part 1
- MongoDB indexing on frequently queried fields
- Efficient validation at schema level
- Connection pooling with Mongoose

### Part 2
- In-memory caching for short-term context
- MongoDB aggregation for statistics
- Efficient vector similarity with NumPy
- Configurable memory limits

---

## 🔐 Security & Best Practices

- Environment variables for sensitive configuration
- Input validation and sanitization
- Error handling without exposing internals
- CORS configuration for API access
- Connection string security

---

## 🧪 Testing

### Part 1
```bash
# Test validation
curl -X POST http://localhost:3000/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"description": "No title"}'
# Expected: 400 Bad Request with validation errors
```

### Part 2
```bash
# Test memory accumulation
# Send 10+ messages and verify:
# - Short-term window maintains last N
# - Summaries generated every M messages
# - Episodes stored with embeddings
# - Relevant facts retrieved semantically
```

---

## 📈 Scalability Considerations

- **Database:** MongoDB Atlas auto-scaling
- **API:** Horizontal scaling with load balancers
- **Memory:** Configurable limits prevent unbounded growth
- **Embeddings:** Batch processing for efficiency
- **Caching:** Redis integration for production deployments

---

## 🛠️ Configuration

### Environment Variables

**Part 1:**
```
MONGODB_URI=mongodb+srv://...
PORT=3000
```

**Part 2:**
```
MONGODB_URI=mongodb+srv://...
OLLAMA_BASE_URL=http://localhost:11434
CHAT_MODEL=phi3:mini
EMBED_MODEL=nomic-embed-text
SHORT_TERM_N=8
SUMMARIZE_EVERY_USER_MSGS=3
TOP_K_EPISODES=5
```

---

## 📝 Dependencies

### Part 1 (Node.js)
```json
{
  "express": "^4.18.2",
  "mongoose": "^7.5.0",
  "cors": "^2.8.5",
  "dotenv": "^16.0.3"
}
```

### Part 2 (Python)
```
fastapi>=0.104.0
uvicorn>=0.24.0
pymongo>=4.15.3
python-dotenv>=1.0.0
requests>=2.31.0
numpy>=1.24.0
```

---

## 🚀 Deployment

### Part 1
- Deploy to Heroku, Railway, or AWS Elastic Beanstalk
- Use MongoDB Atlas for database
- Set environment variables in platform

### Part 2
- Deploy to Railway, Google Cloud Run, or AWS Lambda
- Keep Ollama on separate compute instance
- Configure OLLAMA_BASE_URL to point to Ollama server

---

## 🐛 Troubleshooting

### Common Issues

**Part 1:**
- **Connection refused:** Verify MongoDB URI and network access
- **Validation errors:** Check field types and enum values
- **Port conflicts:** Change PORT in environment

**Part 2:**
- **Ollama timeout:** Ensure ollama serve is running
- **Model not found:** Run ollama pull {model_name}
- **Slow responses:** First request loads model (30-60s normal)
- **Memory errors:** Adjust SHORT_TERM_N and TOP_K_EPISODES

---

## 📚 Technical Highlights

- **RESTful Architecture:** Industry-standard API design
- **Schema Validation:** Data integrity at multiple layers
- **Memory Systems:** Novel multi-tier memory architecture
- **Vector Search:** Semantic retrieval using embeddings
- **Async Operations:** Non-blocking I/O with FastAPI
- **Error Handling:** Comprehensive error management
- **Code Organization:** Clean separation of concerns

---

## 🎓 Use Cases

### Task Management API
- Project management tools
- To-do list applications
- Team task tracking
- Personal productivity apps

### AI Memory System
- Customer support chatbots
- Personal AI assistants
- Educational tutoring systems
- Healthcare conversation tracking
- Research interview analysis

---

## 📄 License

This project is for educational and demonstration purposes.

---

## 👥 Contributing

For questions or suggestions, please open an issue or submit a pull request.

---

## 🔗 Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Express.js Guide](https://expressjs.com/)
- [Mongoose Docs](https://mongoosejs.com/)
- [Ollama](https://ollama.ai/)
- [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)

---

**Built with ❤️ using modern web technologies**