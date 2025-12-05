# Web Application

Next.js application for BandSmith.

## API Mode Toggle

The application supports two API modes: **MOCK** and **REAL**.

### MOCK Mode (Default)

Uses in-memory mock implementation with simulated network delays. Perfect for development and testing without a backend.

- Default mode when `NEXT_PUBLIC_API_MODE` is not set or set to `"MOCK"`
- Deterministic fake scores and tips
- Simulates async evaluation: QUEUED -> DONE in ~1s for Part 1
- No backend required
- All Cypress e2e tests run in MOCK mode

### REAL Mode

Uses the actual Django REST Framework backend API.

- Set `NEXT_PUBLIC_API_MODE=REAL` in your environment
- Requires backend API to be running (see `../infra/README.md` for setup)
- Configure `NEXT_PUBLIC_API_BASE_URL` to point to your API (defaults to `http://localhost:8000`)
- **Note:** Runner audio upload may still be mocked in REAL mode until S3 + Celery integration is complete

### Usage

1. **Set environment variable** (create `.env.local` file in the `web` directory):

   ```bash
   # For MOCK mode (default)
   NEXT_PUBLIC_API_MODE=MOCK
   
   # For REAL mode
   NEXT_PUBLIC_API_MODE=REAL
   NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
   ```

2. **Start the backend** (if using REAL mode):

   ```bash
   cd ../infra
   docker compose up -d
   # Wait for services to start, then run migrations
   docker compose exec api python manage.py migrate
   ```

3. **Start the frontend**:

   ```bash
   npm install
   npm run dev
   ```

### Using the API in Components

**Use the API in your components**:

   ```tsx
   import { useApi } from '@/api/provider';
   
   function MyComponent() {
     const api = useApi();
     
     // Use the API
     const result = await api.runs.getResult('run_123');
     console.log(result);
   }
   ```

**Wrap your app with ApiProvider** (in your root layout or app component):

   ```tsx
   import { ApiProvider } from '@/api/provider';
   
   export default function RootLayout({ children }) {
     return (
       <html>
         <body>
           <ApiProvider>
             {children}
           </ApiProvider>
         </body>
       </html>
     );
   }
   ```

## Development

```bash
npm install
npm run dev
```

