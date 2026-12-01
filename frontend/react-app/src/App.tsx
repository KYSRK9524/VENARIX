
import './App.css'

import { Routes, Route, Navigate } from 'react-router-dom'
import type { ReactNode } from 'react'

import Register from './pages/Register'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import ChangePassword from './pages/ChangePassword'

import { clearAuthSession } from './api/api'


// Protect pages that require authentication
function ProtectedRoute({ children }: { children: ReactNode }) {
  const accessToken = sessionStorage.getItem('venarix_access_token')
  const expiresAt = sessionStorage.getItem('venarix_token_expires_at')

  if (!accessToken) {
    return <Navigate to="/login" replace />
  }

  if (expiresAt && Date.now() >= Number(expiresAt)) {
    clearAuthSession()
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}


// Homepage
function HomePage() {
  return (
    <div className="app">

      {/* Navigation */}
      <header className="navbar">

        <div className="brand">
          <div className="brand-icon">V</div>

          <div className="brand-copy">
            <span className="brand-name">
              VENARIX <span className="brand-highlight">AI</span>
            </span>

            <span className="brand-tagline">
              Your Potential. Intelligently Unlocked.
            </span>
          </div>
        </div>

        <nav className="nav-links">
          <a href="#features">Features</a>
          <a href="#how-it-works">How it works</a>
          <a href="#about">About</a>
        </nav>

        <div className="nav-actions">
          <a href="/login" className="login-button">Sign in</a>
          <a href="/register" className="primary-button">Get Started</a>
        </div>

      </header>


      <main>

        <section className="hero-section">

          {/* All background effects are grouped here */}
          <div className="hero-visual-layer" aria-hidden="true">

            <div className="hero-network">
              <svg viewBox="0 0 1400 650" preserveAspectRatio="none">

                <defs>
                  <linearGradient id="networkGradient">
                    <stop offset="0%" stopColor="#00c8ff" />
                    <stop offset="50%" stopColor="#397bff" />
                    <stop offset="100%" stopColor="#a855f7" />
                  </linearGradient>
                </defs>

                <g className="network-lines">
                  <path d="M0 500 L180 400 L350 470 L530 320 L720 410 L900 250 L1100 350 L1400 180" />
                  <path d="M0 350 L190 270 L370 350 L550 180 L760 280 L960 120 L1200 220 L1400 80" />
                  <path d="M100 650 L250 470 L450 540 L650 350 L850 460 L1050 300 L1300 400" />
                  <path d="M350 0 L450 180 L600 250 L780 120 L950 210 L1150 80" />
                  <path d="M0 560 L350 560 L650 350 L950 350 L1200 220 L1400 220" />
                </g>

                <g className="network-nodes">
                  <circle cx="180" cy="400" r="4" />
                  <circle cx="350" cy="470" r="5" />
                  <circle cx="530" cy="320" r="5" />
                  <circle cx="720" cy="410" r="4" />
                  <circle cx="900" cy="250" r="6" />
                  <circle cx="1100" cy="350" r="5" />
                  <circle cx="190" cy="270" r="4" />
                  <circle cx="550" cy="180" r="5" />
                  <circle cx="960" cy="120" r="5" />
                  <circle cx="650" cy="350" r="6" />
                  <circle cx="1050" cy="300" r="4" />
                </g>

              </svg>
            </div>


            {/* AI Brain */}
            <div className="ai-brain-visual">

              <div className="brain-aura"></div>

              <svg
                className="brain-svg"
                viewBox="0 0 260 210"
                xmlns="http://www.w3.org/2000/svg"
              >

                <defs>
                  <linearGradient id="brainGradient" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor="#00DFFF" />
                    <stop offset="50%" stopColor="#3985FF" />
                    <stop offset="100%" stopColor="#A855F7" />
                  </linearGradient>

                  <radialGradient id="brainFill">
                    <stop offset="0%" stopColor="#167BFF" stopOpacity="0.35" />
                    <stop offset="100%" stopColor="#762BFF" stopOpacity="0.04" />
                  </radialGradient>
                </defs>


                <path
                  className="brain-outline"
                  fill="url(#brainFill)"
                  d="M130 35 C115 15 94 18 80 29 C62 20 42 35 44 54 C25 64 27 84 38 98 C26 115 36 135 52 141 C49 160 69 174 87 165 C103 180 119 169 130 157 C141 169 157 180 173 165 C191 174 211 160 208 141 C224 135 234 115 222 98 C233 84 235 64 216 54 C218 35 198 20 180 29 C166 18 145 15 130 35 Z"
                />

                <g className="brain-folds">
                  <path d="M116 37 C99 43 99 58 108 68 C117 79 108 91 95 95" />
                  <path d="M53 63 C71 55 86 69 81 84 C77 97 90 105 103 105" />
                  <path d="M41 103 C58 94 73 106 71 120 C69 134 82 138 94 134" />
                  <path d="M83 154 C98 143 102 129 94 117" />
                  <path d="M144 37 C161 43 161 58 152 68 C143 79 152 91 165 95" />
                  <path d="M207 63 C189 55 174 69 179 84 C183 97 170 105 157 105" />
                  <path d="M219 103 C202 94 187 106 189 120 C191 134 178 138 166 134" />
                  <path d="M177 154 C162 143 158 129 166 117" />
                </g>

                <g className="brain-circuit">
                  <path d="M73 69 L98 84 L116 75 L130 94 L145 75 L162 84 L187 69" />
                  <path d="M65 119 L89 108 L110 124 L130 111 L150 124 L171 108 L195 119" />
                </g>

                <g className="brain-nodes">
                  <circle cx="73" cy="69" r="4" />
                  <circle cx="98" cy="84" r="4" />
                  <circle cx="116" cy="75" r="4" />
                  <circle cx="130" cy="94" r="5" />
                  <circle cx="145" cy="75" r="4" />
                  <circle cx="162" cy="84" r="4" />
                  <circle cx="187" cy="69" r="4" />
                  <circle cx="89" cy="108" r="4" />
                  <circle cx="130" cy="111" r="5" />
                  <circle cx="171" cy="108" r="4" />
                </g>

              </svg>

              <div className="brain-orbit brain-orbit-one"></div>
              <div className="brain-orbit brain-orbit-two"></div>

              <div className="brain-caption">
                <span className="brain-status-dot"></span>
                AI INTELLIGENCE CORE
              </div>

            </div>

          </div>


          {/* Left column: hero content */}
          <div className="hero-content">

            <div className="announcement">
              NEXT-GENERATION CAREER INTELLIGENCE
            </div>

            <h1>
              Build a resume that
              <span> gets noticed.</span>
            </h1>

            <p className="hero-description">
              Create professional, ATS-friendly resumes tailored to your
              target job using intelligent AI assistance.
            </p>

            <div className="hero-actions">
              <a href="/register" className="primary-button large-button">
                Create My Resume →
              </a>

              <a href="#features" className="secondary-button">
                Explore Features
              </a>
            </div>

            <div className="trust-text">
              Secure · Intelligent · Career-focused
            </div>

          </div>


          {/* Right column: resume preview */}
          <div className="resume-preview">

            <div className="preview-top">
              <span>AI Resume Preview</span>
              <span className="status">ATS Ready</span>
            </div>

            <div className="resume-paper">

              <div className="resume-name">YOUR NAME</div>
              <div className="resume-role">Senior Data Engineer</div>
              <div className="resume-line"></div>

              <div className="resume-heading">PROFESSIONAL SUMMARY</div>
              <div className="resume-placeholder"></div>
              <div className="resume-placeholder short"></div>

              <div className="resume-heading">TECHNICAL SKILLS</div>

              <div className="skill-tags">
                <span>Python</span>
                <span>SQL</span>
                <span>Azure</span>
                <span>AWS</span>
                <span>Databricks</span>
              </div>

              <div className="resume-heading">WORK EXPERIENCE</div>
              <div className="resume-placeholder"></div>
              <div className="resume-placeholder"></div>
              <div className="resume-placeholder short"></div>

            </div>

          </div>

        </section>


        {/* Features */}
        <section className="features-section" id="features">

          <div className="section-heading">
            <span>WHAT WE OFFER</span>

            <h2>
              Everything you need to build a stronger resume
            </h2>

            <p>
              One intelligent platform for your career development.
            </p>
          </div>

          <div className="feature-grid">

            <article className="feature-card">
              <div className="feature-icon">✦</div>
              <h3>AI Resume Generation</h3>
              <p>
                Create professional resumes using your experience
                and target job requirements.
              </p>
            </article>

            <article className="feature-card">
              <div className="feature-icon">◎</div>
              <h3>ATS Optimization</h3>
              <p>
                Improve resume structure, keywords and relevance
                for applicant tracking systems.
              </p>
            </article>

            <article className="feature-card">
              <div className="feature-icon">⌘</div>
              <h3>Job Matching</h3>
              <p>
                Compare your skills and experience against
                job descriptions.
              </p>
            </article>

          </div>

        </section>

      </main>


      <footer className="footer" id="about">
        <span>VENARIX AI Enterprise</span>
        <span>Your Potential. Intelligently Unlocked.</span>
      </footer>

    </div>
  )
}


// Main application routing
function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/register" element={<Register />} />
      <Route path="/login" element={<Login />} />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />

      <Route
        path="/change-password"
        element={
          <ProtectedRoute>
            <ChangePassword />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
