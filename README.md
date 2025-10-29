# Pamir

A robust backend service and web interface for automating media processing workflows using a node-based visual builder.

## 🚀 Features

### Core Workflow Engine
- **Visual Workflow Builder**: Drag-and-drop interface for creating media processing pipelines
- **Service Nodes**: Modular services for different media operations
- **Conditional Logic**: Success/failure paths with visual edge connections
- **Execution Engine**: Asynchronous workflow execution with retry logic

### Service Types
- **Watcher**: File system monitoring with pattern matching and recursive scanning
- **Converter**: Video format conversion with customizable codecs and quality settings
- **Thumbnail**: Image generation from video frames with size/quality options
- **Low Resolution**: Create optimized low-res versions for streaming
- **Transfer**: File operations (copy, move) with verification and buffering
- **FTP Upload**: Remote file transfer with authentication
- **Database**: SQL operations (insert, update, query) with connection pooling
- **MediaInfo**: Metadata extraction and analysis

### Workflow Triggers
- **File System Events**: Automatic execution when files are detected
- **Scheduled**: Cron-based scheduling for periodic workflows
- **Manual**: User-initiated execution via UI or API

### Advanced Features
- **Retry Logic**: Configurable retry attempts with exponential backoff
- **Comprehensive Logging**: Database-persisted logs with filtering and analytics
- **Role-Based Access**: Admin and user roles with secure authentication
- **Real-time Status**: Live workflow execution monitoring

## 🏗️ Architecture

### Backend (FastAPI + Python)
```
server/
├── app/
│   ├── core/           # Configuration and core utilities
│   ├── models.py       # SQLAlchemy database models
│   ├── schemas.py      # Pydantic validation schemas
│   ├── routers/        # API endpoints
│   ├── services/       # Modular service implementations
│   ├── workflow_engine.py  # Workflow execution logic
│   ├── scheduler.py    # Cron job scheduler
│   └── logging_service.py  # Centralized logging
```

### Frontend (React + TypeScript)
```
client/
├── src/
│   ├── modules/        # Feature modules
│   │   ├── auth/       # Authentication
│   │   ├── workflows/  # Workflow management
│   │   ├── logs/       # Log viewing and analytics
│   │   └── users/      # User management
│   └── shared/         # Common utilities and API
```

### Database Schema
- **Users**: Authentication and role management
- **Workflows**: Workflow definitions and metadata
- **WorkflowNodes**: Individual service nodes and connections
- **Triggers**: Workflow execution triggers
- **Logs**: Execution logs with structured metadata

## 🛠️ Setup

### Prerequisites
- Python 3.8+
- Node.js 16+
- FFmpeg (for media processing)
- MediaInfo (for metadata extraction)

### Backend Setup
```bash
cd server
pip install -r requirements.txt

# Set environment variables
export SECRET_KEY="your-secret-key"
export DATABASE_URL="sqlite:///./app.db"

# Initialize database
python -c "from app.db import init_db; init_db()"

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup
```bash
cd client
npm install
npm run dev
```

### Environment Variables
```bash
# Backend (.env)
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///./app.db
LOG_LEVEL=INFO

# Frontend (.env)
VITE_API_BASE_URL=http://localhost:8000
```

## 📖 Usage

### Creating a Workflow

1. **Access Builder**: Navigate to Workflows → Create Workflow
2. **Add Services**: Drag service types from the left panel to the canvas
3. **Configure Nodes**: Click the ⚙️ icon on each node to set parameters
4. **Connect Nodes**: Drag from right handle to left handle to create connections
5. **Set Trigger**: Choose trigger type (File system, Schedule, or Manual)
6. **Save**: Click Save to persist the workflow

### Example: Video Processing Pipeline

```
Watcher → Converter → Thumbnail → Transfer
   ↓         ↓         ↓         ↓
Monitor   Convert    Generate   Upload to
folder    to MP4    thumbnail   FTP server
```

**Configuration:**
- **Watcher**: `watchPath=/videos/input`, `pattern=*.mp4`
- **Converter**: `inputPath={watcher.output}`, `outputPath=/videos/processed/`
- **Thumbnail**: `inputPath={converter.output}`, `width=320`, `height=240`
- **Transfer**: `srcPath={thumbnail.output}`, `destPath=/thumbnails/`

### API Endpoints

#### Authentication
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user info

#### Workflows
- `GET /workflows` - List workflows
- `POST /workflows` - Create workflow
- `PUT /workflows/{id}` - Update workflow
- `DELETE /workflows/{id}` - Delete workflow
- `POST /workflows/{id}/run` - Manually execute workflow

#### Triggers
- `GET /triggers` - List triggers
- `POST /triggers` - Create/update trigger
- `DELETE /triggers/{id}` - Delete trigger

#### Logs
- `GET /logs` - Get logs with filtering
- `GET /logs/statistics` - Get log analytics
- `GET /logs/export` - Export logs in JSON/CSV

## 🔧 Configuration

### Service Settings

#### Watcher Service
```json
{
  "watchPath": "/path/to/watch",
  "pattern": "*.mp4",
  "recursive": true,
  "ensureComplete": true,
  "sizeCheckIntervalMs": 1000,
  "sizeStableChecks": 3
}
```

#### Converter Service
```json
{
  "inputPath": "/input/video.mp4",
  "outputPath": "/output/video.mp4",
  "format": "mp4",
  "crf": 25,
  "videoCodec": "h264",
  "audioCodec": "aac"
}
```

#### Thumbnail Service
```json
{
  "inputPath": "/input/video.mp4",
  "outputPath": "/output/thumb.jpg",
  "width": 320,
  "height": 240,
  "format": "webp",
  "quality": 85,
  "framePosition": 0
}
```

### Cron Schedule Format
```
# Format: minute hour day month weekday
# Examples:
"*/5 * * * *"     # Every 5 minutes
"0 2 * * *"       # Daily at 2 AM
"0 9 * * 1-5"     # Weekdays at 9 AM
```

## 📊 Monitoring & Debugging

### Log Levels
- **DEBUG**: Detailed execution information
- **INFO**: General workflow progress
- **WARNING**: Non-critical issues
- **ERROR**: Execution failures

### Log Filters
- By workflow ID
- By execution ID
- By service type
- By log level
- By time range

### Statistics Dashboard
- Total logs count
- Level distribution
- Service type distribution
- Time-based analytics

## 🚨 Troubleshooting

### Common Issues

#### Workflow Not Executing
1. Check trigger configuration
2. Verify file paths are accessible
3. Review logs for error messages
4. Ensure services have required dependencies

#### Service Failures
1. Check input/output paths
2. Verify FFmpeg/MediaInfo installation
3. Review service-specific error logs
4. Check file permissions

#### Performance Issues
1. Monitor log volume and cleanup old logs
2. Check database performance
3. Review workflow complexity
4. Monitor system resources

### Debug Mode
Enable detailed logging by setting `LOG_LEVEL=DEBUG` in environment variables.

## 🔒 Security

- JWT-based authentication
- Role-based access control
- Input validation with Pydantic
- SQL injection protection
- Secure password hashing

## 📈 Performance

- Asynchronous workflow execution
- Database connection pooling
- Efficient log storage and retrieval
- Optimized file operations
- Background task scheduling

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the logs for error details
2. Review this documentation
3. Open an issue on GitHub
4. Contact the development team (bilalsami.oguz@gmail.com, bilgi.islem@nefes.com.tr)

---

**Built with ❤️ using FastAPI, React, and modern web technologies**
