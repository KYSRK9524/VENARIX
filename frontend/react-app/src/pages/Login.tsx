
import { useState, type FormEvent } from 'react'
import { loginUser } from '../api/api'
import './Register.css'
import { useNavigate } from 'react-router-dom'

function Login() {
  // Login form states
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  // API response states
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const navigate = useNavigate()

  // Login form submission
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setErrorMessage('')
    setSuccessMessage('')
    setIsSubmitting(true)

    try {
      // Authenticate user through FastAPI
      const login_response = await loginUser({
        email: email.trim(),
        password: password,
      })

      // Store JWT for this browser session (MVP)
      sessionStorage.setItem(
        'venarix_access_token',
        login_response.access_token
      )

      // Store token expiration time
      sessionStorage.setItem(
        'venarix_token_expires_at',
        String(Date.now() + login_response.expires_in * 1000)
      )
      navigate('/dashboard', { replace: true })

      setPassword('')

    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Login failed. Please try again.'
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="register-page">

      {/* Animated network background */}
      <div className="network-background" aria-hidden="true">
        <div className="network-glow network-glow-one" />
        <div className="network-glow network-glow-two" />
        <div className="network-grid" />
      </div>

      <section className="register-layout">

        {/* Left panel: VENARIX AI branding */}
        <div className="register-intro">

          <div className="brand">
            <div className="brand-symbol">V</div>

            <div className="brand-details">
              <h1>VENARIX <span>AI</span></h1>

              <p>Enterprise AI Resume Generator</p>

              <p className="brand-tagline">
                Your Potential. Intelligently Unlocked.
              </p>
            </div>
          </div>

          <div className="intro-content">

            <span className="intro-label">
              NEXT-GENERATION CAREER INTELLIGENCE
            </span>

            <h2>
              Welcome Back to
              <span> Your Future</span>
            </h2>

            <p className="intro-description">
              Continue your journey with intelligent
              resume creation, career insights and
              AI-powered job matching.
            </p>

            {/* AI visual */}
            <div className="ai-visual">

              <div className="ai-orbit orbit-one" />
              <div className="ai-orbit orbit-two" />

              <div className="ai-core">
                <span>AI</span>
                <small>INTELLIGENCE</small>
              </div>

              <div className="ai-node node-one">✦</div>
              <div className="ai-node node-two">✧</div>
              <div className="ai-node node-three">✦</div>

            </div>

            {/* Platform features */}
            <div className="feature-grid">

              <div className="feature-card">
                <span>↑</span>
                <div>
                  <strong>Resume Upload</strong>
                  <small>Smart document parsing</small>
                </div>
              </div>

              <div className="feature-card">
                <span>⌁</span>
                <div>
                  <strong>AI Analysis</strong>
                  <small>Intelligent insights</small>
                </div>
              </div>

              <div className="feature-card">
                <span>◎</span>
                <div>
                  <strong>Job Matching</strong>
                  <small>Discover skill gaps</small>
                </div>
              </div>

              <div className="feature-card">
                <span>✧</span>
                <div>
                  <strong>Resume Generation</strong>
                  <small>Professional results</small>
                </div>
              </div>

            </div>
          </div>
        </div>

        {/* Right panel: Login form */}
        <div className="register-card">

          <div className="register-icon">✧</div>

          <h2>Welcome Back</h2>

          <p className="register-subtitle">
            Sign in to continue with VENARIX AI
          </p>

          <form
            className="register-form"
            onSubmit={handleSubmit}
          >

            {/* Email */}
            <div className="form-group">
              <label htmlFor="loginEmail">
                Email Address
              </label>

              <input
                type="email"
                id="loginEmail"
                name="email"
                placeholder="Enter your email"
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>

            {/* Password */}
            <div className="form-group">
              <label htmlFor="loginPassword">
                Password
              </label>

              <input
                type="password"
                id="loginPassword"
                name="password"
                placeholder="Enter your password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            {/* Forgot Password link */}
                <div className="forgot-password-row">
                  <span className="forgot-password-link">
                    Forgot Password?
                  </span>

                  <span className="coming-soon-label">
                    Coming Soon
                  </span>
                </div>

            {/* API error */}
            {errorMessage && (
              <div className="form-error" role="alert">
                {errorMessage}
              </div>
            )}

            {/* API success */}
            {successMessage && (
              <div className="form-success" role="status">
                {successMessage}
              </div>
            )}

            {/* Login button */}
            <button
              type="submit"
              className="register-submit"
              disabled={isSubmitting}
            >
              {isSubmitting ? 'Signing In...' : 'Login'}

              {!isSubmitting && <span>→</span>}
            </button>

          </form>

          <p className="login-prompt">
            Don't have an account?
            <a href="/register">Create Account</a>
          </p>

        </div>
      </section>
    </main>
  )
}

export default Login
