
import { useState, type FormEvent } from 'react'
import { changePassword } from '../api/api'
import './Register.css'

function ChangePassword() {
  // Password input states
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')

  // API response states
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errorMessage, setErrorMessage] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  // New password validation
  const passwordValid =
    newPassword.length >= 8 &&
    /[A-Z]/.test(newPassword) &&
    /[a-z]/.test(newPassword) &&
    /[0-9]/.test(newPassword)

  const passwordsMatch =
    newPassword === confirmPassword &&
    confirmPassword.length > 0

  // Submit password change request
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    setErrorMessage('')
    setSuccessMessage('')

    if (!passwordValid) {
      setErrorMessage(
        'New password must contain at least 8 characters, uppercase, lowercase and number.'
      )
      return
    }

    if (!passwordsMatch) {
      setErrorMessage('New passwords do not match.')
      return
    }

    if (currentPassword === newPassword) {
      setErrorMessage(
        'New password must be different from your current password.'
      )
      return
    }

    setIsSubmitting(true)

    try {
      const result = await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      })

      setSuccessMessage(result.message)

      // Clear the current browser session after password change
      sessionStorage.removeItem('venarix_access_token')
      sessionStorage.removeItem('venarix_token_expires_at')

      // Clear password fields
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')

    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : 'Unable to change password. Please try again.'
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

        {/* VENARIX AI branding */}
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
              ACCOUNT SECURITY
            </span>

            <h2>
              Protect Your
              <span> Digital Identity</span>
            </h2>

            <p className="intro-description">
              Keep your VENARIX AI account secure.
              Update your password regularly and
              protect access to your career information.
            </p>

            <div className="ai-visual">
              <div className="ai-orbit orbit-one" />
              <div className="ai-orbit orbit-two" />

              <div className="ai-core">
                <span>AI</span>
                <small>SECURITY</small>
              </div>

              <div className="ai-node node-one">✦</div>
              <div className="ai-node node-two">✧</div>
              <div className="ai-node node-three">✦</div>
            </div>

            <div className="feature-grid">

              <div className="feature-card">
                <span>⌑</span>
                <div>
                  <strong>Account Protection</strong>
                  <small>Secure authentication</small>
                </div>
              </div>

              <div className="feature-card">
                <span>✧</span>
                <div>
                  <strong>Password Security</strong>
                  <small>Argon2id password hashing</small>
                </div>
              </div>

            </div>
          </div>
        </div>

        {/* Change Password form */}
        <div className="register-card">

          <div className="register-icon">✧</div>

          <h2>Change Password</h2>

          <p className="register-subtitle">
            Update your VENARIX AI account password
          </p>

          <form
            className="register-form"
            onSubmit={handleSubmit}
          >

            {/* Current password */}
            <div className="form-group">
              <label htmlFor="currentPassword">
                Current Password
              </label>

              <input
                type="password"
                id="currentPassword"
                name="currentPassword"
                placeholder="Enter your current password"
                autoComplete="current-password"
                value={currentPassword}
                onChange={(event) =>
                  setCurrentPassword(event.target.value)
                }
                required
              />
            </div>

            {/* New password */}
            <div className="form-group">
              <label htmlFor="newPassword">
                New Password
              </label>

              <input
                type="password"
                id="newPassword"
                name="newPassword"
                placeholder="Create a new password"
                autoComplete="new-password"
                value={newPassword}
                onChange={(event) =>
                  setNewPassword(event.target.value)
                }
                required
              />

              <small>
                Minimum 8 characters, uppercase, lowercase and number.
              </small>
            </div>

            {/* Confirm new password */}
            <div className="form-group">
              <label htmlFor="confirmPassword">
                Confirm New Password
              </label>

              <input
                type="password"
                id="confirmPassword"
                name="confirmPassword"
                placeholder="Confirm your new password"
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

            {/* Error message */}
            {errorMessage && (
              <div className="form-error" role="alert">
                {errorMessage}
              </div>
            )}

            {/* Success message */}
            {successMessage && (
              <div className="form-success" role="status">
                {successMessage}
                <p>Please log in again using your new password.</p>
                <a href="/login">Go to Login</a>
              </div>
            )}

            {/* Submit button */}
            {!successMessage && (
              <button
                type="submit"
                className="register-submit"
                disabled={isSubmitting || !passwordValid || !passwordsMatch}
              >
                {isSubmitting
                  ? 'Updating Password...'
                  : 'Update Password'}

                {!isSubmitting && <span>→</span>}
              </button>
            )}

          </form>

          <p className="login-prompt">
            <a href="/login">Back to Login</a>
          </p>

        </div>
      </section>
    </main>
  )
}

export default ChangePassword
