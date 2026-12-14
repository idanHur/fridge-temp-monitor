import { lazy, Suspense } from 'react'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router'
import OverviewPage from './pages/OverviewPage'
import ReportPage from './pages/ReportPage'
import UploadPage from './pages/UploadPage'
import './styles.css'

// The chart library is large, so it loads only when a fridge page is opened.
const FridgePage = lazy(() => import('./pages/FridgePage'))

export default function App() {
  return (
    <BrowserRouter>
      <header>
        <h1>Fridge monitor</h1>
        <nav>
          <NavLink to="/" end>Fridges</NavLink>
          <NavLink to="/upload">Upload</NavLink>
          <NavLink to="/report">Report</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/fridges/:id" element={<Suspense fallback={<p role="status">Loading…</p>}><FridgePage /></Suspense>} />
          <Route path="/report" element={<ReportPage />} />
          <Route path="*" element={<p>This page is not built yet.</p>} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
