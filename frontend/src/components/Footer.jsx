import React from 'react'
import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="st-navy-bg mt-16 text-white">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-8 px-4 py-10 sm:flex-row sm:items-center sm:px-6 lg:px-8">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-2xl font-black tracking-tight text-white">ST</span>
            <span className="h-3.5 w-7 rounded-full bg-gradient-to-r from-[#90cea1] to-[#01b4e4]" />
          </div>
          <p className="mt-2 text-xs text-white/70">
            Movie Success Prediction & Box-Office Intelligence © {new Date().getFullYear()}
          </p>
        </div>

        <div className="flex flex-wrap gap-6 text-sm font-medium text-white/85">
          <Link to="/movies" className="hover:text-[#01b4e4]">Movies</Link>
          <Link to="/predict" className="hover:text-[#01b4e4]">Predict</Link>
          <Link to="/analytics" className="hover:text-[#01b4e4]">Analytics</Link>
          <Link to="/actors" className="hover:text-[#01b4e4]">People</Link>
          <Link to="/genres" className="hover:text-[#01b4e4]">Genres</Link>
          <a href="http://127.0.0.1:8000/admin/" target="_blank" rel="noreferrer" className="hover:text-[#01b4e4]">
            Admin
          </a>
        </div>
      </div>
    </footer>
  )
}
