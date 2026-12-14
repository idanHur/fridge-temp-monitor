import { BrowserRouter, NavLink, Route, Routes } from 'react-router'
import OverviewPage from './pages/OverviewPage'
import UploadPage from './pages/UploadPage'
import './styles.css'

export default function App() {
  return (
    <BrowserRouter>
      <header>
        <h1>Fridge monitor</h1>
        <nav>
          <NavLink to="/" end>Fridges</NavLink>
          <NavLink to="/upload">Upload</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="*" element={<p>This page is not built yet.</p>} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
