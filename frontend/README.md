# Savvitic Frontend

React + TypeScript frontend for Savvitic - a Reddit saved posts search engine.

## 📋 Table of Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [Configuration](#configuration)
- [Development](#development)
- [Component Architecture](#component-architecture)
- [State Management](#state-management)
- [Routing](#routing)
- [Building for Production](#building-for-production)
- [Deployment](#deployment)

## 🎯 Overview

The Savvitic frontend is a modern React application built with TypeScript, Vite, and shadcn/ui components. It provides a clean, responsive interface for users to authenticate with Reddit, manage their saved posts, and search through their content.

## 🛠 Tech Stack

- **Framework**: React 18.3.1
- **Language**: TypeScript 5.8
- **Build Tool**: Vite 7.1
- **UI Components**: shadcn/ui (Radix UI primitives)
- **Styling**: Tailwind CSS 3.4
- **State Management**:
  - TanStack Query (React Query 5.83) for server state
  - Context API for client state
- **HTTP Client**: Axios 1.13.1
- **Routing**: React Router DOM 6.30
- **Form Handling**: React Hook Form 7.61 + Zod 3.25
- **Icons**: Lucide React 0.462
- **Date Handling**: date-fns 3.6
- **Code Quality**: ESLint + TypeScript ESLint

## 📁 Project Structure

```
frontend/
├── public/                     # Static assets
├── src/
│   ├── components/            # React components
│   │   ├── ui/               # shadcn/ui components (Radix UI)
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── dialog.tsx
│   │   │   └── ...
│   │   └── ...               # Custom components
│   ├── contexts/             # React Context providers
│   │   └── AuthContext.tsx  # Authentication state
│   ├── hooks/               # Custom React hooks
│   ├── lib/                 # Utilities and configurations
│   │   ├── api.ts          # Axios instance with interceptors
│   │   └── utils.ts        # Helper functions
│   ├── pages/              # Page components
│   │   ├── Landing.tsx     # Landing page (public)
│   │   ├── Dashboard.tsx   # Dashboard (protected)
│   │   └── AuthCallback.tsx # OAuth redirect handler
│   ├── App.tsx             # Main app component with routing
│   ├── main.tsx            # App entry point
│   └── index.css           # Global styles (Tailwind imports)
├── .gitignore
├── components.json         # shadcn/ui configuration
├── eslint.config.js       # ESLint configuration
├── index.html             # HTML entry point
├── package.json           # Dependencies and scripts
├── postcss.config.js      # PostCSS configuration
├── tailwind.config.ts     # Tailwind CSS configuration
├── tsconfig.json          # TypeScript configuration
├── vite.config.ts         # Vite configuration
└── README.md              # This file
```

## 🚀 Setup Instructions

### Prerequisites

- **Node.js**: Version 16 or higher
- **Package Manager**: npm, yarn, pnpm, or bun
- **Backend**: Savvitic backend must be running (see [backend README](../backend/README.md))

### 1. Installation

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies (choose one)
npm install
# or
yarn install
# or
pnpm install
# or
bun install
```

### 2. Environment Configuration

Create a `.env` file in the `frontend/` directory:

```bash
# Create .env file
touch .env  # On Windows: type nul > .env
```

Add the following environment variable:

```env
# Backend API URL
VITE_API_URL=http://localhost:8000/api
```

> **Note**: All environment variables in Vite must be prefixed with `VITE_` to be exposed to the client.

### 3. Start Development Server

```bash
# Start the Vite development server
npm run dev

# Server will start at http://localhost:8080
```

The development server includes:
- Hot Module Replacement (HMR) for instant updates
- Fast refresh for React components
- TypeScript type checking
- Automatic browser opening

### 4. Verify Installation

1. Open http://localhost:8080 in your browser
2. You should see the Savvitic landing page
3. Ensure the backend is running at http://localhost:8000
4. Try clicking "Connect Reddit" to test the OAuth flow

## ⚙️ Configuration

### Vite Configuration

Located in `vite.config.ts`:

```typescript
{
  server: {
    host: "::",      // Listen on all interfaces
    port: 8080       // Development server port
  },
  resolve: {
    alias: {
      "@": "/src"    // Path alias for imports
    }
  }
}
```

### Path Aliases

Use the `@/` alias to import from `src/`:

```typescript
// Instead of: import { Button } from '../../components/ui/button'
import { Button } from '@/components/ui/button'
```

### Tailwind CSS

Configuration in `tailwind.config.ts`:
- Custom color schemes
- shadcn/ui theming
- Typography plugin
- Animation utilities

### TypeScript

Configuration in `tsconfig.json`:
- Strict type checking disabled for flexibility
- ES2020 target
- Path aliases configured
- React JSX transform

## 🔨 Development

### Available Scripts

```bash
# Start development server (http://localhost:8080)
npm run dev

# Build for production
npm run build

# Build for development (with source maps)
npm run build:dev

# Preview production build
npm run preview

# Run ESLint
npm run lint
```

### Development Workflow

1. **Start the backend server** (see [backend README](../backend/README.md))
2. **Start the frontend dev server**:
   ```bash
   npm run dev
   ```
3. **Make changes** - HMR will automatically update the browser
4. **Check for errors** - TypeScript and ESLint run automatically
5. **Test the app** - Navigate through the UI to test changes

### Adding New Components

#### shadcn/ui Components

Use the shadcn CLI to add pre-built components:

```bash
# Add a new shadcn/ui component
npx shadcn@latest add <component-name>

# Example: Add a dialog component
npx shadcn@latest add dialog
```

Components are added to `src/components/ui/`.

#### Custom Components

Create new components in `src/components/`:

```typescript
// src/components/MyComponent.tsx
import React from 'react'

interface MyComponentProps {
  title: string
}

export const MyComponent: React.FC<MyComponentProps> = ({ title }) => {
  return <div>{title}</div>
}
```

### Code Style

#### TypeScript
- Use functional components with TypeScript
- Define prop types with interfaces
- Use type inference where possible
- Avoid `any` type when possible

#### React
- Use React hooks (useState, useEffect, etc.)
- Keep components small and focused
- Extract reusable logic into custom hooks
- Use proper component composition

#### Styling
- Use Tailwind CSS utility classes
- Follow shadcn/ui patterns for component styling
- Use the `cn()` utility for conditional classes:
  ```typescript
  import { cn } from '@/lib/utils'

  <div className={cn("base-class", condition && "conditional-class")} />
  ```

### Linting

```bash
# Run ESLint
npm run lint

# Fix auto-fixable issues
npm run lint -- --fix
```

ESLint configuration includes:
- TypeScript ESLint rules
- React hooks rules
- React refresh rules

## 🏗 Component Architecture

### UI Components (`src/components/ui/`)

Pre-built, accessible components from shadcn/ui:
- Based on Radix UI primitives
- Fully customizable with Tailwind CSS
- Accessible by default (ARIA compliant)
- Examples: Button, Card, Dialog, Dropdown, Input, etc.

### Custom Components

Build custom components using UI primitives:

```typescript
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'

export const MyFeature = () => {
  return (
    <Card>
      <Button>Click me</Button>
    </Card>
  )
}
```

### Component Patterns

1. **Presentational Components**: Focus on UI, receive data via props
2. **Container Components**: Handle logic and state, pass data to presentational components
3. **Higher-Order Components**: Wrap components to add functionality (e.g., authentication)

## 📊 State Management

### Global State (Context API)

#### Authentication Context

Located in `src/contexts/AuthContext.tsx`:

```typescript
const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider: React.FC<Props> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  // Methods: login, logout, refreshToken, fetchUser

  return (
    <AuthContext.Provider value={{ user, loading, ... }}>
      {children}
    </AuthContext.Provider>
  )
}

// Use in components
const { user, loading } = useAuth()
```

### Server State (React Query)

React Query manages all server data:

```typescript
import { useQuery, useMutation } from '@tanstack/react-query'
import { api } from '@/lib/api'

// Fetch data
const { data, isLoading, error } = useQuery({
  queryKey: ['posts'],
  queryFn: () => api.get('/posts/')
})

// Mutate data
const mutation = useMutation({
  mutationFn: (newPost) => api.post('/posts/', newPost),
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['posts'] })
  }
})
```

Benefits:
- Automatic caching
- Background refetching
- Optimistic updates
- Request deduplication

### Local State

Use React hooks for component-specific state:

```typescript
const [count, setCount] = useState(0)
const [isOpen, setIsOpen] = useState(false)
```

## 🛣 Routing

### Route Structure

Defined in `src/App.tsx` using React Router:

```typescript
<Routes>
  <Route path="/" element={<Landing />} />
  <Route path="/auth/callback" element={<AuthCallback />} />
  <Route path="/dashboard" element={
    <ProtectedRoute>
      <Dashboard />
    </ProtectedRoute>
  } />
</Routes>
```

### Protected Routes

The `<ProtectedRoute>` component checks authentication:

```typescript
const ProtectedRoute = ({ children }) => {
  const { user, loading } = useAuth()

  if (loading) return <div>Loading...</div>
  if (!user) return <Navigate to="/" />

  return children
}
```

### Navigation

```typescript
import { useNavigate } from 'react-router-dom'

const navigate = useNavigate()

// Navigate programmatically
navigate('/dashboard')
```

## 🌐 API Integration

### Axios Instance

Located in `src/lib/api.ts`:

```typescript
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  withCredentials: true
})

// Request interceptor: Add JWT token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor: Handle 401 errors (token refresh)
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      // Attempt token refresh
      // Retry original request
    }
    return Promise.reject(error)
  }
)
```

### Making API Requests

```typescript
import { api } from '@/lib/api'

// GET request
const response = await api.get('/auth/user/')

// POST request
const response = await api.post('/posts/', { title: 'New Post' })

// With React Query
const { data } = useQuery({
  queryKey: ['user'],
  queryFn: () => api.get('/auth/user/').then(res => res.data)
})
```

## 📦 Building for Production

### Production Build

```bash
# Create optimized production build
npm run build

# Output directory: dist/
```

The build process:
1. Runs TypeScript type checking
2. Bundles and minifies JavaScript
3. Optimizes CSS (removes unused Tailwind classes)
4. Optimizes images and assets
5. Generates source maps (optional)

### Build Output

```
dist/
├── assets/
│   ├── index-[hash].js      # Main bundle
│   ├── index-[hash].css     # Styles
│   └── ...                  # Other assets
└── index.html               # Entry HTML
```

### Preview Production Build

```bash
# Build and preview
npm run build
npm run preview

# Preview server starts at http://localhost:4173
```

## 🚀 Deployment

### Environment Variables

Set production environment variables:

```env
VITE_API_URL=https://api.yourdomain.com/api
```

### Static Hosting

The `dist/` folder can be deployed to any static hosting service:

#### Netlify
```bash
# Install Netlify CLI
npm install -g netlify-cli

# Deploy
netlify deploy --prod --dir=dist
```

#### Vercel
```bash
# Install Vercel CLI
npm install -g vercel

# Deploy
vercel --prod
```

#### Traditional Web Server (Nginx, Apache)

Upload the `dist/` folder to your web server and configure:

**Nginx example:**
```nginx
server {
  listen 80;
  server_name yourdomain.com;
  root /path/to/dist;

  location / {
    try_files $uri $uri/ /index.html;
  }
}
```

### Important Deployment Notes

1. **SPA Routing**: Configure your server to redirect all routes to `index.html`
2. **Environment Variables**: Set `VITE_API_URL` to your production backend URL
3. **HTTPS**: Always use HTTPS in production
4. **CORS**: Ensure backend allows requests from your frontend domain

## 🐛 Troubleshooting

### Common Issues

**1. "Failed to fetch" errors**
- Check that backend is running at `VITE_API_URL`
- Verify CORS settings in backend
- Check browser console for specific error

**2. "Module not found" errors**
- Run `npm install` to install dependencies
- Check that path aliases are configured correctly in `tsconfig.json` and `vite.config.ts`

**3. Tailwind styles not applying**
- Verify `index.css` imports Tailwind directives
- Check that `tailwind.config.ts` includes all content paths
- Restart dev server after config changes

**4. TypeScript errors**
- Run `npm run build` to see all TypeScript errors
- Check `tsconfig.json` for strict mode settings
- Ensure all dependencies have type definitions

**5. OAuth redirect not working**
- Check that `FRONTEND_URL` in backend `.env` matches your frontend URL
- Verify callback route exists in React Router
- Check browser console for errors

### Debug Mode

1. Open browser DevTools (F12)
2. Check Console tab for errors
3. Check Network tab for failed requests
4. Use React DevTools extension for component debugging

## 📚 Additional Resources

- [React Documentation](https://react.dev/)
- [TypeScript Documentation](https://www.typescriptlang.org/docs/)
- [Vite Documentation](https://vitejs.dev/)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [shadcn/ui Documentation](https://ui.shadcn.com/)
- [React Query Documentation](https://tanstack.com/query/latest)
- [React Router Documentation](https://reactrouter.com/)

## 🤝 Contributing

When contributing to the frontend:

1. Follow the existing code structure and patterns
2. Use TypeScript for all new code
3. Follow the component architecture guidelines
4. Write clear, descriptive component and prop names
5. Use Tailwind CSS for styling (avoid custom CSS when possible)
6. Test your changes across different screen sizes
7. Run `npm run lint` before committing
8. Update this README for significant changes

---

For more information, see the [main project README](../README.md).
