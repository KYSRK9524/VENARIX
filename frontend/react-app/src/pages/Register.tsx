
import { useState, type FormEvent } from 'react'
import { registerUser } from '../api/api'
import './Register.css'

function Register() {
  // Form input states
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  // API response states
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // Password validation
  const passwordValid =
    password.length >= 8 &&
    /[A-Z]/.test(password) &&
    /[a-z]/.test(password) &&
    /[0-9]/.test(password)

  const passwordsMatch =
    password === confirmPassword && confirmPassword.length > 0

  // Registration API submission
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setErrorMessage('')
    setSuccessMessage('')

    if (!passwordValid) {
      setErrorMessage(
        'Password must contain at least 8 characters, uppercase, lowercase and a number.'
      )
      return
    }

    if (!passwordsMatch) {
      setErrorMessage('Passwords do not match.')
      return
    }

    setIsSubmitting(true)

    try {
      const user_data = await registerUser({
        full_name: fullName.trim(),
        email: email.trim(),
        password: password,
      })

      setSuccessMessage(
        `Account created successfully! Welcome, ${user_data.full_name}. You can now log in.`
      )

      // Clear the form after successful registration
      setFullName('')
      setEmail('')
      setPassword('')
      setConfirmPassword('')

    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Registration failed. Please try again.'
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
              AI-Powered Resume
              <span> Intelligence</span>
            </h2>

            <p className="intro-description">
              Create. Analyze. Improve. Match. Upskill.
              Unlock your career potential with intelligent AI.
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

            {/* AI feature cards */}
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

        {/* Right panel: Registration form */}
        <div className="register-card">

          <div className="register-icon">✧</div>

          <h2>Create Your Account</h2>

          <p className="register-subtitle">
            Start your AI-powered career journey with VENARIX AI
          </p>

          <form
            className="register-form"
            onSubmit={handleSubmit}
          >

            {/* Full Name */}
            <div className="form-group">
              <label htmlFor="fullName">Full Name</label>

              <input
                type="text"
                id="fullName"
                name="fullName"
                placeholder="Enter your full name"
                autoComplete="name"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                required
              />
            </div>

            {/* Email */}
            <div className="form-group">
              <label htmlFor="email">Email Address</label>

              <input
                type="email"
                id="email"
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
              <label htmlFor="password">Password</label>

              <input
                type="password"
                id="password"
                name="password"
                placeholder="Create a password"
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />

              <small>
                Minimum 8 characters, uppercase, lowercase and number.
              </small>
            </div>

            {/* Confirm Password */}
            <div className="form-group">
              <label htmlFor="confirmPassword">
                Confirm Password
              </label>

              <input
                type="password"
                id="confirmPassword"
                name="confirmPassword"
                placeholder="Confirm your password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(event) =>
                  setConfirmPassword(event.target.value)
                }
                required
              />

              {confirmPassword.length > 0 && (
                <small
                  className={
                    passwordsMatch
                      ? 'password-success'
                      : 'password-error'
                  }
                >
                  {passwordsMatch
                    ? 'Passwords match'
                    : 'Passwords do not match'}
                </small>
              )}
            </div>

            {/* API error message */}
            {errorMessage && (
              <div className="form-error" role="alert">
                {errorMessage}
              </div>
            )}

            {/* API success message */}
            {successMessage && (
              <div className="form-success" role="status">
                {successMessage}
              </div>
            )}

            {/* Submit button */}
            <button
              type="submit"
              className="register-submit"
              disabled={
                isSubmitting ||
                !passwordValid ||
                !passwordsMatch
              }
            >
              {isSubmitting
                ? 'Creating Account...'
                : 'Create Account'}

              {!isSubmitting && <span>→</span>}
            </button>

          </form>

          <p className="login-prompt">
            Already have an account?
            <a href="/login">Login</a>
          </p>

        </div>
      </section>
    </main>
  )
}

export default Register
