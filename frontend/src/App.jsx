import React from 'react'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import Footer from './components/Footer'
import HomePage from './pages/HomePage'
import MoviesPage from './pages/MoviesPage'
import MovieDetailPage from './pages/MovieDetailPage'
import PredictPage from './pages/PredictPage'
import AnalyticsPage from './pages/AnalyticsPage'
import PeoplePage from './pages/PeoplePage'
import PersonDetailPage from './pages/PersonDetailPage'
import GenresPage from './pages/GenresPage'

function PageWrap({ children }) {
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      {children}
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col">
        <Navbar />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/movies" element={<MoviesPage />} />
            <Route path="/movies/:id" element={<MovieDetailPage />} />
            <Route path="/predict" element={<PageWrap><PredictPage /></PageWrap>} />
            <Route path="/analytics" element={<PageWrap><AnalyticsPage /></PageWrap>} />
            <Route path="/actors" element={<PeoplePage type="actors" />} />
            <Route path="/actors/:id" element={<PageWrap><PersonDetailPage type="actors" /></PageWrap>} />
            <Route path="/directors" element={<PeoplePage type="directors" />} />
            <Route path="/directors/:id" element={<PageWrap><PersonDetailPage type="directors" /></PageWrap>} />
            <Route path="/genres" element={<PageWrap><GenresPage /></PageWrap>} />
            <Route path="*" element={<HomePage />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  )
}
