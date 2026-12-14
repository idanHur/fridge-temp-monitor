import { lazy, Suspense } from 'react'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router'
import HistoryPage from './pages/HistoryPage'
import LoggerPage from './pages/LoggerPage'
import Icon from './components/Icon'
import OverviewPage from './pages/OverviewPage'
import ReportPage from './pages/ReportPage'
import SettingsPage from './pages/SettingsPage'
import UploadPage from './pages/UploadPage'
import './styles.css'

// The chart library is large, so it loads only when a fridge page is opened.
const FridgePage = lazy(() => import('./pages/FridgePage'))

export default function App() {
  return (
    <BrowserRouter>
      <header className="appbar">
        <div className="brand">
          <span className="logo"><Icon name="logo" /></span>
          <div>
            <h1>Fridge monitor</h1>
            <p>Squanchy Bakery</p>
          </div>
        </div>
        <nav aria-label="Main">
          <NavLink to="/" end><Icon name="home" />Fridges</NavLink>
          <NavLink to="/upload"><Icon name="upload" />Upload</NavLink>
          <NavLink to="/report"><Icon name="report" />Report</NavLink>
          <NavLink to="/settings"><Icon name="settings" />Settings</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/fridges/:id" element={<Suspense fallback={<p role="status">Loading…</p>}><FridgePage /></Suspense>} />
          <Route path="/report" element={<ReportPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/history" element={<HistoryPage />} />
          <Route path="/loggers/:number" element={<LoggerPage />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
