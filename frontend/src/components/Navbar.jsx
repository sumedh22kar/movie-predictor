import React, { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Menu, Search, X } from 'lucide-react'

const navItems = [
  { to: '/movies', label: 'Movies' },
  { to: '/predict', label: 'Predict' },
  { to: '/analytics', label: 'Analytics' },
  { to: '/actors', label: 'People' },
  { to: '/directors', label: 'Directors' },
  { to: '/genres', label: 'Genres' },
]

export default function Navbar() {
  const [query, setQuery] = useState('')
  const [mobileOpen, setMobileOpen] = useState(false)
  const navigate = useNavigate()

  const handleSearch = (e) => {
    e.preventDefault()
    const trimmed = query.trim()
    navigate(trimmed ? `/movies?q=${encodeURIComponent(trimmed)}` : '/movies')
    setMobileOpen(false)
  }

  return (
    <header className="st-navy-bg sticky top-0 z-50 text-white shadow-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-6 px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-7">
          <Link to="/" className="flex shrink-0 items-center gap-2">
            <span className="text-2xl font-black tracking-tight text-white">
              ST
            </span>
            <span className="h-3.5 w-7 rounded-full bg-gradient-to-r from-[#90cea1] to-[#01b4e4]" />
          </Link>

          <nav className="hidden items-center gap-1 md:flex">
            {navItems.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `rounded px-3 py-1.5 text-sm font-semibold transition-colors ${
                    isActive
                      ? 'text-[#01b4e4]'
                      : 'text-white/90 hover:text-[#01b4e4]'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          <form onSubmit={handleSearch} className="hidden sm:block">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#01b4e4]" />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search movies..."
                className="h-9 w-48 rounded-full border border-white/15 bg-white/10 pl-9 pr-4 text-sm text-white placeholder-white/60 focus:border-[#01b4e4] focus:bg-white focus:text-neutral-900 focus:placeholder-neutral-400 focus:outline-none lg:w-60"
              />
            </div>
          </form>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="inline-flex h-9 w-9 items-center justify-center rounded text-white/90 hover:bg-white/10 md:hidden"
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-white/10 bg-[#032541] px-4 py-3 md:hidden">
          <form onSubmit={handleSearch} className="mb-3 flex gap-2 sm:hidden">
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search movies, people..."
              className="h-9 flex-1 rounded-full bg-white px-4 text-sm text-neutral-900 focus:outline-none"
            />
            <button
              type="submit"
              className="h-9 rounded-full bg-[#01b4e4] px-4 text-sm font-bold text-[#032541]"
            >
              Go
            </button>
          </form>
          <div className="flex flex-col gap-1">
            {navItems.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `rounded px-3 py-2 text-sm font-semibold ${
                    isActive ? 'bg-white/10 text-[#01b4e4]' : 'text-white/90 hover:bg-white/5'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </div>
        </div>
      )}
    </header>
  )
}
