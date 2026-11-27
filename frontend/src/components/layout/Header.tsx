
import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { Menu, ChevronRight } from 'lucide-react'

import api from '../../services/api'

import type {
  BackendStatus,
  HealthResponse,
} from '../../types'

interface HeaderProps {
  onMenuClick: () => void
}

const pageTitles: Record<string, string> = {
  '/': 'Overview',
  '/documents': 'Documents',
  '/ask': 'Ask AI',
  '/evaluation': 'Evaluation',
}

export default function Header({
  onMenuClick,
}: HeaderProps) {
  const location = useLocation()

  const [status, setStatus] =
    useState<BackendStatus>('checking')

  useEffect(() => {
    const controller = new AbortController()

    async function checkHealth() {
      try {
        const response =
          await api.get<HealthResponse>('/health', {
            timeout: 5000,
            signal: controller.signal,
          })

        if (!controller.signal.aborted) {
          setStatus(
            response.data.status === 'healthy'
              ? 'online'
              : 'offline'
          )
        }
      } catch {
        if (!controller.signal.aborted) {
          setStatus('offline')
        }
      }
    }

    void checkHealth()

    const interval = window.setInterval(
      checkHealth,
      30000
    )

    return () => {
      controller.abort()
      window.clearInterval(interval)
    }
  }, [])

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-line bg-white/95 px-4 backdrop-blur md:px-8">

      {/* Breadcrumb */}

      <div className="flex items-center gap-3">

        <button
          onClick={onMenuClick}
          aria-label="Open navigation"
          className="text-body lg:hidden"
        >
          <Menu size={23} />
        </button>

        <span className="hidden text-sm text-muted sm:inline">
          Workspace
        </span>

        <ChevronRight
          size={15}
          className="hidden text-slate-300 sm:block"
        />

        <h2 className="text-sm font-semibold text-heading">
          {pageTitles[location.pathname] ?? 'Workspace'}
        </h2>

      </div>

      {/* Backend status */}

      <div className="flex items-center gap-4">

        <div
          role="status"
          className={`
            flex items-center gap-2 rounded-full
            border px-3 py-1.5 text-xs font-medium
            ${
              status === 'online'
                ? 'border-emerald-200 bg-emerald-50 text-success'
                : status === 'offline'
                  ? 'border-red-200 bg-red-50 text-danger'
                  : 'border-amber-200 bg-amber-50 text-warning'
            }
          `}
        >
          <span
            className={`
              h-2 w-2 rounded-full
              ${
                status === 'online'
                  ? 'bg-success'
                  : status === 'offline'
                    ? 'bg-danger'
                    : 'animate-pulse bg-warning'
              }
            `}
          />

          {status === 'online'
            ? 'Backend online'
            : status === 'offline'
              ? 'Backend offline'
              : 'Connecting...'}
        </div>

        <div className="hidden h-8 w-px bg-line sm:block" />

        <div className="hidden h-9 w-9 items-center justify-center rounded-full border border-blue-100 bg-primary-light text-xs font-semibold text-primary sm:flex">
          DD
        </div>

      </div>

    </header>
  )
}
