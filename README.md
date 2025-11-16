# Savvitic

<div align="center">

**Organize Your Reddit Saved Posts**

A powerful search engine for your Reddit saved posts. Organize, search, and resurface your saved content in one clean dashboard.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Django 5.2.7](https://img.shields.io/badge/Django-5.2.7-green.svg)](https://www.djangoproject.com/)
[![React 18](https://img.shields.io/badge/React-18-blue.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-blue.svg)](https://www.typescriptlang.org/)

</div>

## 📋 Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Project Structure](#project-structure)
- [Documentation](#documentation)
- [Environment Variables](#environment-variables)
- [Development](#development)
- [Contributing](#contributing)
- [License](#license)

## 🎯 Overview

Savvitic is a full-stack web application that solves the problem of managing and rediscovering content saved on Reddit. Users can securely connect their Reddit account, import all saved posts, and use powerful search and organization features to manage their content effectively.

### How It Works

1. **Connect**: Securely authenticate with your Reddit account using OAuth 2.0
2. **Import**: Automatically fetch all your saved Reddit posts
3. **Organize**: Tag, categorize, and search through your saved content
4. **Resurface**: Set reminders to revisit important content later

## ✨ Key Features

- 🔍 **Powerful Search**: Full-text search across all your Reddit saves
- 🏷️ **Smart Organization**: Tag and categorize posts for easy retrieval
- ⏰ **Reminders**: Set reminders to revisit important content
- 📱 **Responsive Design**: Clean, mobile-friendly interface built with shadcn/ui
- 🔐 **Secure Authentication**: Reddit OAuth 2.0 with JWT token management
- 🚀 **Modern Stack**: Built with Django REST Framework and React + TypeScript
- 💡 **Open Source**: Free to use, modify, and self-host under MIT license

## 🛠 Tech Stack

### Backend
- **Framework**: Django 5.2.7
- **API**: Django REST Framework 3.16.1
- **Authentication**:
  - Reddit OAuth 2.0
  - JWT (djangorestframework-simplejwt 5.5.1)
- **Database**: SQLite (development), PostgreSQL-ready (production)
- **API Documentation**: drf-spectacular (OpenAPI 3.0)
- **Code Quality**: Ruff (linting & formatting)

### Frontend
- **Framework**: React 18.3.1
- **Language**: TypeScript 5.8
- **Build Tool**: Vite 7.1
- **UI Components**: shadcn/ui (Radix UI primitives)
- **Styling**: Tailwind CSS 3.4
- **State Management**:
  - TanStack Query (React Query 5.83)
  - Context API
- **HTTP Client**: Axios 1.13.1
- **Routing**: React Router DOM 6.30

## 🏗 Architecture

### Backend Architecture

```
backend/
├── authentication/          # User auth & Reddit OAuth
│   ├── models.py           # Custom User model with Reddit fields
│   ├── views.py            # OAuth login/callback endpoints
│   └── serializers.py      # User & token serializers
├── config/
│   ├── settings/
│   │   ├── base.py         # Shared settings
│   │   ├── development.py  # Dev settings (SQLite, DEBUG=True)
│   │   └── production.py   # Production settings
│   └── urls.py             # URL routing
└── manage.py
```

**Key Design Patterns:**
- Custom User model extending `AbstractUser` with Reddit OAuth fields
- Environment-based settings (development/production)
- JWT authentication with token refresh & blacklisting
- OAuth state management for CSRF protection

### Frontend Architecture

```
frontend/
├── src/
│   ├── components/
│   │   ├── ui/            # shadcn/ui components
│   │   └── ...            # Custom components
│   ├── contexts/
│   │   └── AuthContext.tsx # Global auth state
│   ├── lib/
│   │   └── api.ts         # Axios instance with interceptors
│   ├── pages/
│   │   ├── Landing.tsx    # Public landing page
│   │   ├── Dashboard.tsx  # Protected dashboard
│   │   └── AuthCallback.tsx # OAuth redirect handler
│   └── App.tsx            # Routing & providers
```

**Key Design Patterns:**
- Protected routes with authentication checks
- Automatic JWT token refresh on 401 errors
- Context API for global auth state
- React Query for server state caching

### Authentication Flow

```mermaid
sequenceDiagram
    User->>Frontend: Click "Connect Reddit"
    Frontend->>Backend: GET /api/auth/reddit/login/
    Backend->>Backend: Generate OAuth state
    Backend-->>Frontend: Return Reddit OAuth URL
    Frontend->>Reddit: Redirect to OAuth URL
    Reddit->>User: Authorization prompt
    User->>Reddit: Approve
    Reddit->>Backend: Redirect to /callback with code
    Backend->>Reddit: Exchange code for tokens
    Reddit-->>Backend: Access & refresh tokens
    Backend->>Backend: Create/update User
    Backend->>Backend: Generate JWT tokens
    Backend-->>Frontend: Redirect with JWT tokens
    Frontend->>Frontend: Store tokens in localStorage
    Frontend->>Backend: GET /api/auth/user/ (with JWT)
    Backend-->>Frontend: User profile
    Frontend->>User: Show dashboard
```

## 🚀 Quick Start

### Prerequisites

- **Backend**: Python 3.9+ and pip
- **Frontend**: Node.js 16+ and npm (or bun)
- **Reddit App**: Create a Reddit application at https://www.reddit.com/prefs/apps
  - App type: Web app
  - Redirect URI: `http://127.0.0.1:8000/api/auth/reddit/callback/`

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/maniishbhusal/Savvitic.git
   cd Savvitic
   ```

2. **Set up the backend**
   ```bash
   cd backend

   # Create virtual environment
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate

   # Install dependencies
   pip install -r requirements.txt

   # Create .env file
   cp .env.example .env  # Then edit with your Reddit app credentials

   # Run migrations
   python manage.py migrate

   # Start development server
   python manage.py runserver
   ```

3. **Set up the frontend**
   ```bash
   cd ../frontend

   # Install dependencies
   npm install  # or: bun install

   # Create .env file
   cp .env.example .env

   # Start development server
   npm run dev  # or: bun run dev
   ```

4. **Access the application**
   - Frontend: http://localhost:8080
   - Backend API: http://127.0.0.1:8000/api
   - API Documentation: http://127.0.0.1:8000/api/docs/
   - Django Admin: http://127.0.0.1:8000/admin/

## 📁 Project Structure

```
Savvitic/
├── backend/                 # Django backend
│   ├── authentication/      # Auth app (User model, OAuth)
│   ├── config/             # Django settings & URL config
│   ├── manage.py
│   ├── requirements.txt
│   └── README.md           # Backend-specific docs
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── contexts/       # Context providers
│   │   ├── lib/           # Utilities (API client, etc.)
│   │   └── pages/         # Page components
│   ├── package.json
│   └── README.md          # Frontend-specific docs
├── CLAUDE.md              # AI assistant guidelines
└── README.md              # This file
```

## 📚 Documentation

- **[Backend Documentation](./backend/README.md)**: Detailed backend setup, API reference, and development guide
- **[Frontend Documentation](./frontend/README.md)**: Frontend setup, component architecture, and development workflow
- **[CLAUDE.md](./CLAUDE.md)**: Comprehensive project guidelines for AI-assisted development

## 🔧 Environment Variables

### Backend (`backend/.env`)

```env
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:8080

# Reddit OAuth
REDDIT_CLIENT_ID=your-reddit-client-id
REDDIT_CLIENT_SECRET=your-reddit-client-secret
REDDIT_REDIRECT_URI=http://127.0.0.1:8000/api/auth/reddit/callback/

# Frontend URL (for redirects)
FRONTEND_URL=http://localhost:8080
```

### Frontend (`frontend/.env`)

```env
VITE_API_URL=http://localhost:8000/api
```

## 🔨 Development

### Backend Development

```bash
cd backend

# Run development server
python manage.py runserver

# Create database migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser for admin panel
python manage.py createsuperuser

# Code formatting
ruff format .

# Linting
ruff check .
```

### Frontend Development

```bash
cd frontend

# Development server (with HMR)
npm run dev

# Type checking
npx tsc --noEmit

# Linting
npm run lint

# Production build
npm run build

# Preview production build
npm run preview
```

### Testing the OAuth Flow

1. Ensure both backend and frontend servers are running
2. Navigate to http://localhost:8080
3. Click "Connect Reddit" button
4. Authorize the app on Reddit
5. You should be redirected back to the dashboard with your user info

### Common Issues

- **CORS errors**: Verify `CORS_ALLOWED_ORIGINS` in backend matches frontend URL
- **OAuth redirect mismatch**: Ensure Reddit app redirect URI matches `REDDIT_REDIRECT_URI` in backend `.env`
- **Token refresh fails**: Check that JWT secret keys are properly configured

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Guidelines

- Follow the existing code style (use Ruff for backend, ESLint for frontend)
- Write clear commit messages
- Update documentation for significant changes
- Test your changes thoroughly

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [Django](https://www.djangoproject.com/) and [React](https://reactjs.org/)
- UI components from [shadcn/ui](https://ui.shadcn.com/)
- Icons from [Lucide](https://lucide.dev/)
- Inspired by the need to better manage Reddit saved posts

## 📞 Support

If you encounter any issues or have questions:

- Open an issue on [GitHub Issues](https://github.com/maniishbhusal/Savvitic/issues)
- Check the [documentation](./CLAUDE.md) for detailed technical information

---

<div align="center">
Made with ❤️ by the Savvitic team
</div>
