# GramSense AI

Village-level agricultural decision support system with AI-driven scenario simulation for sustainable farming in rural India.

## 🌾 Overview

GramSense AI helps Panchayat members and farmers make data-driven decisions about crop allocation, water management, and livelihood optimization. The system uses machine learning to simulate different agricultural scenarios and provides actionable recommendations in simple, accessible language.

## ✨ Features

✅ **Scenario Simulation** - Create and compare different crop allocation strategies  
✅ **AI-Powered Predictions** - ML models for yield, water consumption, and income  
✅ **Water Budget Management** - Track and optimize groundwater usage  
✅ **Livelihood Impact Analysis** - Understand effects on income, labor, and food security  
✅ **Approval Workflow** - Panchayat members can review and approve scenarios  
✅ **Role-Based Access** - Different permissions for farmers, panchayat members, and extension officers  
✅ **Progressive Web App (PWA)** - Install on mobile devices, works offline  
✅ **Simple Language** - Jargon-free explanations accessible to all education levels

## 🚀 Quick Start

### Prerequisites
- Python 3.11+ with Conda
- Node.js 18+
- AWS Account (for deployment)

### Backend Setup

```powershell
# Activate conda environment
conda activate gramsense

# Install dependencies
cd backend
pip install -r requirements.txt

# Run database migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload
```

Backend will be available at: http://localhost:8000

### Frontend Setup

```powershell
# Install dependencies
cd frontend
npm install

# Start development server
npm run dev
```

Frontend will be available at: http://localhost:3000

### Demo Accounts

- **Panchayat Member**: 9876543210 / password123
- **Farmer**: 9876543211 / password123
- **Extension Officer**: 9876543212 / password123

## 🏗️ Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.11)
- **Database**: SQLite (dev), PostgreSQL (production)
- **ML Models**: Scikit-learn, XGBoost
- **API**: RESTful with automatic OpenAPI docs

### Frontend
- **Framework**: React 18 + TypeScript
- **Styling**: TailwindCSS
- **Build Tool**: Vite
- **PWA**: Service Workers for offline support
- **State Management**: React Context API

### ML & Data
- **Yield Prediction**: Random Forest Regressor
- **Water Consumption**: Gradient Boosting
- **Income Prediction**: XGBoost
- **Optimization**: Multi-objective optimization (NSGA-II)
- **Data Sources**: ICRISAT, data.gov.in APIs

### Deployment
- **Frontend**: AWS Amplify / Vercel
- **Backend**: AWS Lambda / App Runner / Render.com
- **Database**: AWS RDS (PostgreSQL)
- **CDN**: CloudFront
- **CI/CD**: GitHub Actions + Amplify

## 🔧 Development

### Running Tests

```powershell
# Backend tests
cd backend
pytest

# Frontend tests
cd frontend
npm test
```

### API Documentation

When backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Database Migrations

```powershell
cd backend

# Create new migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Environment Variables

Create `.env` files:

**Backend** (`backend/.env`):
```
DATABASE_URL=sqlite:///./gramsense.db
AWS_REGION=ap-south-1
ENVIRONMENT=development
```

**Frontend** (`frontend/.env`):
```
VITE_API_URL=http://localhost:8000/api/v1
```

## 📁 Project Structure

```
GramSense/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/      # API routes
│   │   ├── core/                  # Config, database, AWS clients
│   │   ├── models/                # SQLAlchemy models
│   │   ├── services/              # Business logic
│   │   └── main.py                # FastAPI app
│   ├── ml/
│   │   ├── models/                # Trained ML models
│   │   ├── data/                  # Training data
│   │   └── scripts/               # Training scripts
│   ├── alembic/                   # Database migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/            # Reusable components
│   │   ├── contexts/              # React contexts (Auth)
│   │   ├── pages/                 # Page components
│   │   ├── services/              # API clients
│   │   └── App.tsx
│   ├── public/
│   │   └── manifest.json          # PWA manifest
│   └── package.json
├── .kiro/specs/                   # Spec-driven development
├── docs/                          # Documentation
└── README.md
```

## 🚢 Deployment

### Option 1: AWS Amplify + Render (Recommended)

**Frontend (Amplify)**:
1. Push code to GitHub
2. Connect Amplify to your repo
3. Auto-deploys on every push

**Backend (Render.com)**:
1. Connect Render to your GitHub repo
2. Configure build settings
3. Auto-deploys on every push

See `AWS_DEPLOYMENT_GUIDE.md` for detailed instructions.

### Option 2: Full AWS Stack

- Frontend: AWS Amplify
- Backend: AWS Lambda or App Runner
- Database: AWS RDS (PostgreSQL)
- Storage: S3
- CDN: CloudFront

### Quick Deploy Commands

```powershell
# Build frontend
cd frontend
npm run build

# Deploy to Amplify (after setup)
amplify publish

# Or manual upload to Amplify Console
# Drag and drop the 'dist' folder
```

## 📚 Documentation

- **Deployment Guide**: `AWS_DEPLOYMENT_GUIDE.md`
- **Authentication**: `AUTHENTICATION_FEATURE.md`
- **Database Setup**: `backend/docs/DATABASE_README.md`
- **Real-time Data**: `REAL_TIME_DATA_INTEGRATION.md`
- **ML Training**: `ML_MODEL_TRAINING_RESULTS.md`
- **API Docs**: http://localhost:8000/docs (when running)

## 🗺️ Roadmap

### Phase 1: Core MVP ✅
- [x] Scenario simulation
- [x] ML predictions
- [x] Water budget management
- [x] Approval workflow
- [x] Authentication & authorization
- [x] PWA support

### Phase 2: Voice Interface (Planned)
- [ ] AWS Transcribe integration
- [ ] AWS Polly for text-to-speech
- [ ] Regional language support (Hindi, Telugu, Kannada)
- [ ] Voice-based scenario creation

### Phase 3: SMS/IVR (Planned)
- [ ] AWS SNS for SMS notifications
- [ ] AWS Connect for IVR
- [ ] Phone-based access for low-literacy users
- [ ] SMS alerts for approvals

### Phase 4: Advanced Features (Future)
- [ ] Historical data analysis
- [ ] Seasonal recommendations
- [ ] Market price integration
- [ ] Weather forecasting
- [ ] Soil health monitoring

## 🤝 Contributing

This is a private project. For questions or contributions, please contact the project maintainers.

## 📄 License

Proprietary - GramSense AI Project

## 👥 Team

Developed for rural agricultural communities in India.

---

**Built with ❤️ for sustainable farming**
