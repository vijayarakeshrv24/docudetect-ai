
import { lazy, Suspense } from 'react'

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from 'react-router-dom'

import { LoaderCircle } from 'lucide-react'

import AppLayout from './components/layout/AppLayout'

const DashboardPage = lazy(
  () => import('./pages/DashboardPage')
)

const DocumentsPage = lazy(
  () => import('./pages/DocumentsPage')
)

const AskPage = lazy(
  () => import('./pages/AskPage')
)

const EvaluationPage = lazy(
  () => import('./pages/EvaluationPage')
)

function PageLoading() {
  return (
    <div
      role="status"
      className="flex min-h-[60vh] flex-col items-center justify-center"
    >
      <div className="rounded-xl bg-primary-light p-4">
        <LoaderCircle
          size={30}
          className="animate-spin text-primary"
        />
      </div>

      <p className="mt-4 text-sm font-medium text-heading">
        Loading workspace...
      </p>

      <p className="mt-1 text-xs text-muted">
        Preparing your research environment
      </p>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route
            index
            element={
              <Suspense fallback={<PageLoading />}>
                <DashboardPage />
              </Suspense>
            }
          />

          <Route
            path="documents"
            element={
              <Suspense fallback={<PageLoading />}>
                <DocumentsPage />
              </Suspense>
            }
          />

          <Route
            path="ask"
            element={
              <Suspense fallback={<PageLoading />}>
                <AskPage />
              </Suspense>
            }
          />

          <Route
            path="evaluation"
            element={
              <Suspense fallback={<PageLoading />}>
                <EvaluationPage />
              </Suspense>
            }
          />

          <Route
            path="*"
            element={<Navigate to="/" replace />}
          />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
