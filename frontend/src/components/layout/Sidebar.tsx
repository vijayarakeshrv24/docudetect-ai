
import { NavLink } from 'react-router-dom'
import {
  ScanSearch,
  LayoutDashboard,
  Files,
  MessageSquare,
  ChartNoAxesCombined,
  X,
  BookOpen,
} from 'lucide-react'

interface SidebarProps {
  open: boolean
  onClose: () => void
}

const navigation = [
  {
    name: 'Overview',
    path: '/',
    icon: LayoutDashboard,
  },
  {
    name: 'Documents',
    path: '/documents',
    icon: Files,
  },
  {
    name: 'Ask AI',
    path: '/ask',
    icon: MessageSquare,
  },
  {
    name: 'Evaluation',
    path: '/evaluation',
    icon: ChartNoAxesCombined,
  },
]

export default function Sidebar({
  open,
  onClose,
}: SidebarProps) {
  return (
    <>
      {open && (
        <button
          aria-label="Close navigation"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-slate-900/30 backdrop-blur-sm lg:hidden"
        />
      )}

      <aside
        className={`
          fixed inset-y-0 left-0 z-50
          flex w-64 flex-col
          border-r border-line bg-surface
          transition-transform duration-300
          lg:translate-x-0
          ${open ? 'translate-x-0' : '-translate-x-full'}
        `}
      >
        {/* Brand */}

        <div className="flex items-center gap-3 px-5 py-6">

          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-primary text-white">
            <ScanSearch size={25} />
          </div>

          <div className="flex-1">
            <h1 className="text-base font-bold tracking-tight text-heading">
              DocuDetect
              <span className="text-primary"> AI</span>
            </h1>

            <p className="mt-0.5 text-[11px] text-muted">
              Research workspace
            </p>
          </div>

          <button
            onClick={onClose}
            aria-label="Close sidebar"
            className="text-muted lg:hidden"
          >
            <X size={20} />
          </button>

        </div>

        <div className="mx-5 border-t border-line" />

        {/* Navigation */}

        <nav className="flex-1 px-3 py-6">

          <p className="mb-3 px-3 text-[11px] font-semibold tracking-widest text-muted">
            WORKSPACE
          </p>

          <div className="space-y-1">

            {navigation.map((item) => {
              const Icon = item.icon

              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/'}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-lg
                    px-3 py-3 text-sm font-medium
                    transition-colors
                    ${
                      isActive
                        ? 'bg-primary-light text-primary'
                        : 'text-body hover:bg-slate-100'
                    }`
                  }
                >
                  <Icon size={19} strokeWidth={1.8} />
                  {item.name}
                </NavLink>
              )
            })}

          </div>

        </nav>

        {/* Sidebar footer */}

        <div className="border-t border-line p-4">

          <div className="rounded-xl border border-line bg-background p-4">

            <BookOpen
              size={20}
              className="mb-3 text-primary"
            />

            <p className="text-xs font-semibold text-heading">
              Intelligent Research
            </p>

            <p className="mt-1 text-xs leading-relaxed text-muted">
              Evidence-driven insights from your
              technical documentation.
            </p>

          </div>

          <p className="mt-4 text-center text-[11px] text-muted">
            DocuDetect AI · Version 1.0
          </p>

        </div>

      </aside>
    </>
  )
}
