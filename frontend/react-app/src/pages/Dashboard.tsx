
import {
  useEffect,
  useState,
  type FormEvent,
  type ChangeEvent,
} from 'react'

import { Link, useNavigate } from 'react-router-dom'
import {
  getCurrentUser,
  clearAuthSession,
  uploadResume,
  matchResumeToJob,
  downloadJobMatchReport,
  tailorResumeToJob,
  saveTailoringDraftReview,
  approveTailoringDraft,
  downloadApprovedTailoringDocx,
  type UserResponse,
  type ResumeUploadResponse,
  type JobMatchResponse,
  type ResumeTailoringResponse,
  type TailoringDecision,
} from '../api/api'

import './Dashboard.css'


// ==========================================
// STEP 1: DASHBOARD COMPONENT
// ==========================================

function Dashboard() {

  // Safely render evidence-backed fields returned by the tailoring API.
  const displayEvidence = (value?: { content?: string } | null) =>
    value?.content?.trim() || ''



  // --------------------------------------
  // USER PROFILE STATE
  // --------------------------------------

  const [userData, setUserData] =
    useState<UserResponse | null>(null)

  const [isLoading, setIsLoading] =
    useState(true)

  const [errorMessage, setErrorMessage] =
    useState('')


  // --------------------------------------
  // RESUME ANALYSIS STATE
  // --------------------------------------

  const [selectedFile, setSelectedFile] =
    useState<File | null>(null)

  const [isUploading, setIsUploading] =
    useState(false)

  const [uploadError, setUploadError] =
    useState('')

  const [uploadResult, setUploadResult] =
    useState<ResumeUploadResponse | null>(null)


  // --------------------------------------
  // JOB MATCHING STATE
  // --------------------------------------

  const [matchFile, setMatchFile] =
    useState<File | null>(null)

  const [jobDescription, setJobDescription] =
    useState('')

  const [isMatching, setIsMatching] =
    useState(false)

  const [matchError, setMatchError] =
    useState('')

  const [jobMatchResult, setJobMatchResult] =
    useState<JobMatchResponse | null>(null)


  // --------------------------------------
  // REPORT DOWNLOAD STATE
  // --------------------------------------

  const [isDownloadingReport, setIsDownloadingReport] =
    useState(false)

  const [reportDownloadError, setReportDownloadError] =
    useState('')

  const [reportDownloadSuccess, setReportDownloadSuccess] =
    useState(false)


  // --------------------------------------
  // AI RESUME TAILORING STATE
  // --------------------------------------

  const [tailoringFile, setTailoringFile] =
    useState<File | null>(null)

  const [tailoringJobDescription, setTailoringJobDescription] =
    useState('')

  const [isTailoring, setIsTailoring] =
    useState(false)

  const [tailoringError, setTailoringError] =
    useState('')

  const [tailoringResult, setTailoringResult] =
    useState<ResumeTailoringResponse | null>(null)

  // Keep the exact extracted source text in memory for the final document.
  const [originalResumeText, setOriginalResumeText] = useState('')
  const [isDownloadingTailored, setIsDownloadingTailored] = useState(false)
  const [tailoredDownloadError, setTailoredDownloadError] = useState('')
  const [tailoredDownloadSuccess, setTailoredDownloadSuccess] = useState(false)


  const navigate = useNavigate()

  // Avoid asking candidates to reconfirm a team-size range that
  // is already satisfied by a documented team size in the resume.
  function isRedundantTeamSizeQuestion(question: string): boolean {
    if (!/team|people|direct reports|staff/i.test(question)) {
      return false
    }

    const range = question.match(/\b(\d+)\s*[-–]\s*(\d+)\b/)
    if (!range) {
      return false
    }

    const minimum = Number(range[1])
    const maximum = Number(range[2])

    const documentedTeamSizes = tailoringResult?.tailoring_preview.sections
      .flatMap((section) => [...section.paragraphs, ...section.bullets])
      .flatMap((item) => item.source_evidence)
      .map((evidence) => evidence.match(/\bteam of\s+(\d+)\b/i)?.[1])
      .filter((value): value is string => Boolean(value))
      .map(Number) ?? []

    return documentedTeamSizes.some(
      (size) => size >= minimum && size <= maximum
    )
  }

  // Hide team-size requirements already satisfied by documented evidence.
  function isRequirementAlreadySatisfied(requirement: string): boolean {
    return isRedundantTeamSizeQuestion(requirement)
  }


  // ==========================================
  // STEP 2: LOAD USER PROFILE
  // ==========================================

  useEffect(() => {

    let isMounted = true

    async function loadUserProfile() {

      try {

        const profile = await getCurrentUser()

        if (isMounted) {
          setUserData(profile)
        }

      } catch (error) {

        if (isMounted) {

          setErrorMessage(
            error instanceof Error
              ? error.message
              : 'Unable to load your profile.'
          )

          if (
            !sessionStorage.getItem(
              'venarix_access_token'
            )
          ) {
            navigate('/login', {
              replace: true,
            })
          }
        }

      } finally {

        if (isMounted) {
          setIsLoading(false)
        }
      }
    }

    loadUserProfile()

    return () => {
      isMounted = false
    }

  }, [navigate])


  // ==========================================
  // STEP 3: RESUME FILE SELECTION
  // ==========================================

  function handleFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const file = event.target.files?.[0] ?? null

    setSelectedFile(file)

    setUploadError('')

    setUploadResult(null)
  }


  // ==========================================
  // STEP 4: UPLOAD AND ANALYZE RESUME
  // ==========================================

  async function handleResumeUpload(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault()

    if (!selectedFile) {

      setUploadError(
        'Please choose a resume file first.'
      )

      return
    }

    setIsUploading(true)

    setUploadError('')

    setUploadResult(null)

    try {

      const result = await uploadResume(
        selectedFile
      )

      setUploadResult(result)

    } catch (error) {

      setUploadError(
        error instanceof Error
          ? error.message
          : 'Resume upload failed. Please try again.'
      )

      if (
        !sessionStorage.getItem(
          'venarix_access_token'
        )
      ) {
        navigate('/login', {
          replace: true,
        })
      }

    } finally {

      setIsUploading(false)
    }
  }


  // ==========================================
  // STEP 5: JOB MATCH FILE SELECTION
  // ==========================================

  function handleMatchFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const file = event.target.files?.[0] ?? null

    setMatchFile(file)

    setMatchError('')

    setReportDownloadError('')

    setReportDownloadSuccess(false)

    setJobMatchResult(null)
  }


  // ==========================================
  // STEP 6: JOB DESCRIPTION INPUT
  // ==========================================

  function handleJobDescriptionChange(
    event: ChangeEvent<HTMLTextAreaElement>
  ) {

    setJobDescription(event.target.value)

    setMatchError('')

    setReportDownloadError('')

    setReportDownloadSuccess(false)

    setJobMatchResult(null)
  }


  // ==========================================
  // STEP 7: MATCH RESUME WITH JOB
  // ==========================================

  async function handleJobMatch(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault()

    if (!matchFile) {

      setMatchError(
        'Please select a resume file.'
      )

      return
    }

    if (!jobDescription.trim()) {

      setMatchError(
        'Please enter the target job description.'
      )

      return
    }

    setIsMatching(true)

    setMatchError('')

    setReportDownloadError('')

    setReportDownloadSuccess(false)

    setJobMatchResult(null)

    try {

      const result = await matchResumeToJob(
        matchFile,
        jobDescription
      )

      setJobMatchResult(result)

    } catch (error) {

      setMatchError(
        error instanceof Error
          ? error.message
          : 'Job matching failed. Please try again.'
      )

      if (
        !sessionStorage.getItem(
          'venarix_access_token'
        )
      ) {
        navigate('/login', {
          replace: true,
        })
      }

    } finally {

      setIsMatching(false)
    }
  }


  // ==========================================
  // STEP 8: DOWNLOAD JOB MATCH WORD REPORT
  // ==========================================

  async function handleDownloadReport() {

    if (!jobMatchResult) {

      setReportDownloadError(
        'No job matching report is available.'
      )

      return
    }

    setIsDownloadingReport(true)

    setReportDownloadError('')

    setReportDownloadSuccess(false)

    try {

      await downloadJobMatchReport(
        jobMatchResult
      )

      setReportDownloadSuccess(true)

    } catch (error) {

      setReportDownloadError(
        error instanceof Error
          ? error.message
          : 'Unable to download the Word report.'
      )

      if (
        !sessionStorage.getItem(
          'venarix_access_token'
        )
      ) {
        navigate('/login', {
          replace: true,
        })
      }

    } finally {

      setIsDownloadingReport(false)
    }
  }


  // ==========================================
  // STEP 9: AI RESUME TAILORING FILE SELECTION
  // ==========================================

  function handleTailoringFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const file = event.target.files?.[0] ?? null

    setTailoringFile(file)
    setTailoringError('')
    setTailoringResult(null)
    setOriginalResumeText('')
    setTailoredDownloadError('')
    setTailoredDownloadSuccess(false)

    if (!file) {
      return
    }

    const allowedExtensions = ['.pdf', '.docx', '.doc']
    const fileName = file.name.toLowerCase()
    const isAllowedFile = allowedExtensions.some((extension) =>
      fileName.endsWith(extension)
    )

    if (!isAllowedFile) {
      setTailoringFile(null)
      setTailoringError('Please select a PDF, DOCX or DOC resume.')
      event.target.value = ''
      return
    }

    if (file.size > 5 * 1024 * 1024) {
      setTailoringFile(null)
      setTailoringError('Resume file size cannot exceed 5 MB.')
      event.target.value = ''
    }
  }


  // ==========================================
  // STEP 10: GENERATE AI RESUME TAILORING PREVIEW
  // ==========================================

  async function generateFreshTailoringProposal(): Promise<void> {
    if (!tailoringFile) {
      setTailoringError('Please select your resume file first.')
      return
    }

    if (tailoringJobDescription.trim().length < 50) {
      setTailoringError(
        'Please enter a complete job description containing at least 50 characters.'
      )
      return
    }

    setIsTailoring(true)
    setTailoringError('')
    setTailoredDownloadError('')
    setTailoredDownloadSuccess(false)
    setTailoringResult(null)

    try {
      // Extract the original resume only once per selected file.
      // Subsequent proposals always use the same original File and job description.
      let sourceText = originalResumeText
      if (!sourceText.trim()) {
        const sourceResult: ResumeUploadResponse = await uploadResume(tailoringFile)
        sourceText = sourceResult.extracted_text
        if (!sourceText?.trim()) {
          throw new Error(
            'VENARIX could not extract readable text from this resume. Please try a text-based PDF or DOCX file.'
          )
        }
        setOriginalResumeText(sourceText)
      }

      // Never send a previous AI proposal back to the tailoring API.
      const result = await tailorResumeToJob(
  tailoringFile,
  tailoringJobDescription.trim()
)

// Keep the API response in portal state only. Do not download draft JSON.
setTailoringResult(result)
      
    } catch (error) {
      setTailoringError(
        error instanceof Error
          ? error.message
          : 'Resume tailoring failed. Please try again.'
      )

      if (!sessionStorage.getItem('venarix_access_token')) {
        navigate('/login', { replace: true })
      }
    } finally {
      setIsTailoring(false)
    }
  }

  async function handleResumeTailoring(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()
    await generateFreshTailoringProposal()
  }

  async function handleDeclineAndRegenerate() {
    // Discard the visible proposal, then request a completely new one
    // from the unchanged original file and original job description.
    setTailoringResult(null)
    await generateFreshTailoringProposal()
  }

  function buildFullApprovalDecisions(
    preview: ResumeTailoringResponse['tailoring_preview']
  ): Record<string, TailoringDecision> {
    // The candidate's single explicit approval click approves every item
    // currently shown in the complete evidence-verified preview.
    const decisions: Record<string, TailoringDecision> = { name: 'approved' }

    preview.contact.forEach((_, index) => {
      decisions[`contact.${index}`] = 'approved'
    })

    preview.sections.forEach((section, sectionIndex) => {
      section.paragraphs.forEach((_, itemIndex) => {
        decisions[`sections.${sectionIndex}.paragraphs.${itemIndex}`] = 'approved'
      })
      section.bullets.forEach((_, itemIndex) => {
        decisions[`sections.${sectionIndex}.bullets.${itemIndex}`] = 'approved'
      })
    })

    preview.employment_history?.forEach((job, jobIndex) => {
      ;(['job_title', 'employer', 'employment_dates', 'location'] as const).forEach((field) => {
        if (job[field]) decisions[`employment_history.${jobIndex}.${field}`] = 'approved'
      })
      job.bullets?.forEach((_, bulletIndex) => {
        decisions[`employment_history.${jobIndex}.bullets.${bulletIndex}`] = 'approved'
      })
    })

    preview.projects?.forEach((project, projectIndex) => {
      ;(['project_name', 'description'] as const).forEach((field) => {
        if (project[field]) decisions[`projects.${projectIndex}.${field}`] = 'approved'
      })
      project.responsibilities?.forEach((_, itemIndex) => {
        decisions[`projects.${projectIndex}.responsibilities.${itemIndex}`] = 'approved'
      })
    })

    preview.education?.forEach((education, educationIndex) => {
      ;(['degree', 'institution', 'education_dates', 'location'] as const).forEach((field) => {
        if (education[field]) decisions[`education.${educationIndex}.${field}`] = 'approved'
      })
    })

    return decisions
  }

  async function handleDownloadTailoredResume() {
    if (!tailoringResult?.draft_id) {
      setTailoredDownloadError(
        'The saved resume draft ID is missing. Please generate the preview again.'
      )
      return
    }

    setIsDownloadingTailored(true)
    setTailoredDownloadError('')
    setTailoredDownloadSuccess(false)

    try {
      const decisions = buildFullApprovalDecisions(tailoringResult.tailoring_preview)

      // Persist candidate review decisions first, then formally approve in Neon.
      const reviewResult = await saveTailoringDraftReview(
        tailoringResult.draft_id,
        decisions
      )
      if (reviewResult.status !== 'in_review') {
        throw new Error('VENARIX could not save the resume review. The document was not approved.')
      }

      const approval = await approveTailoringDraft(tailoringResult.draft_id)
      if (approval.status !== 'approved') {
        throw new Error('VENARIX did not confirm approval. The document will not be downloaded.')
      }

      // Required five-second delay begins only after backend approval succeeds.
      await new Promise<void>((resolve) => window.setTimeout(resolve, 5000))

      const approvedDocx = await downloadApprovedTailoringDocx(tailoringResult.draft_id)
      const downloadUrl = URL.createObjectURL(approvedDocx)
      const link = window.document.createElement('a')
      const safeRole = (approval.target_role || 'Tailored_Resume')
        .replace(/[^a-z0-9]+/gi, '_')
        .replace(/^_+|_+$/g, '')

      link.href = downloadUrl
      link.download = `VENARIX_${safeRole || 'Tailored_Resume'}.docx`
      window.document.body.appendChild(link)
      link.click()
      window.document.body.removeChild(link)
      window.setTimeout(() => URL.revokeObjectURL(downloadUrl), 1000)

      setTailoredDownloadSuccess(true)
    } catch (error) {
      setTailoredDownloadError(
        error instanceof Error
          ? error.message
          : 'Unable to approve and download the tailored Word document.'
      )
    } finally {
      setIsDownloadingTailored(false)
    }
  }


  // ==========================================
  // STEP 11: LOGOUT
  // ==========================================

  function handleLogout() {

    clearAuthSession()

    navigate('/login', {
      replace: true,
    })
  }


  // ==========================================
  // STEP 12: LOADING SCREEN
  // ==========================================

  if (isLoading) {

    return (
      <main className="dashboard-loading">

        <div className="dashboard-loader" />

        <p>
          Loading your VENARIX AI workspace...
        </p>

      </main>
    )
  }


  // ==========================================
  // STEP 13: PROFILE ERROR
  // ==========================================

  if (!userData) {

    return (
      <main className="dashboard-loading">

        <h2>Unable to load dashboard</h2>

        <p>
          {errorMessage || 'Please log in again.'}
        </p>

        <Link to="/login">
          Go to Login
        </Link>

      </main>
    )
  }


  // ==========================================
  // STEP 14: RESUME ANALYSIS SECTIONS
  // ==========================================

  const analysis = uploadResult?.analysis

  const analysisSections = analysis
    ? [
        {
          title: 'Technical Skills',
          items: analysis.technical_skills,
        },
        {
          title: 'Key Strengths',
          items: analysis.key_strengths,
        },
        {
          title: 'Experience Highlights',
          items: analysis.experience_highlights,
        },
        {
          title: 'Improvement Areas',
          items: analysis.improvement_areas,
        },
        {
          title: 'Recommendations',
          items: analysis.recommendations,
        },
        {
          title: 'Missing Information',
          items: analysis.missing_information,
        },
      ]
    : []


  // ==========================================
  // STEP 15: JOB MATCH SUMMARY
  // ==========================================

  const jobMatch = jobMatchResult?.match

  const matchedCount =
    jobMatch?.matched_requirements.length ?? 0

  const partiallyMatchedCount =
    jobMatch?.partially_matched_requirements.length ?? 0

  const notEvidencedCount =
    jobMatch?.not_evidenced_requirements.length ?? 0

  const tailoringPreview = tailoringResult?.tailoring_preview

  const visibleConfirmationQuestions =
    tailoringPreview?.candidate_confirmation_questions.filter(
      (question) => !isRedundantTeamSizeQuestion(question)
    ) ?? []

  const visibleRequirementsNotAdded =
    tailoringPreview?.job_requirements_not_added.filter(
      (requirement) => !isRequirementAlreadySatisfied(requirement)
    ) ?? []


  // ==========================================
  // STEP 16: DASHBOARD UI
  // ==========================================

  return (

    <main className="dashboard-page">


      {/* ================================== */}
      {/* TOP NAVIGATION */}
      {/* ================================== */}

      <header className="dashboard-header">

        <div className="dashboard-brand">

          <div className="dashboard-brand-symbol">
            V
          </div>

          <div>
            <h1>
              VENARIX <span>AI</span>
            </h1>

            <small>
              Enterprise AI Resume Generator
            </small>
          </div>

        </div>


        <nav className="dashboard-nav">

          <Link
            to="/dashboard"
            className="dashboard-nav-active"
          >
            Dashboard
          </Link>

          <Link to="/change-password">
            Change Password
          </Link>

          <button
            type="button"
            className="dashboard-logout"
            onClick={handleLogout}
          >
            Logout
          </button>

        </nav>

      </header>


      {/* ================================== */}
      {/* MAIN CONTENT */}
      {/* ================================== */}

      <section className="dashboard-content">


        {/* ================================== */}
        {/* WELCOME SECTION */}
        {/* ================================== */}

        <div className="dashboard-welcome">

          <div>

            <span className="dashboard-eyebrow">
              YOUR CAREER INTELLIGENCE WORKSPACE
            </span>

            <h2>
              Welcome back,{' '}
              <span>{userData.full_name}</span>!
            </h2>

            <p>
              Your VENARIX AI career workspace is ready.
              Let's build your next career opportunity.
            </p>

          </div>

          <div className="dashboard-user-avatar">
            {userData.full_name.charAt(0).toUpperCase()}
          </div>

        </div>


        {/* ================================== */}
        {/* ACCOUNT INFORMATION */}
        {/* ================================== */}

        <section className="dashboard-profile">

          <div>

            <span className="dashboard-section-label">
              ACCOUNT INFORMATION
            </span>

            <h3>My Profile</h3>

          </div>

          <div className="dashboard-profile-details">

            <div>
              <small>Full Name</small>
              <strong>{userData.full_name}</strong>
            </div>

            <div>
              <small>Email Address</small>
              <strong>{userData.email}</strong>
            </div>

            <div>
              <small>Account Status</small>
              <strong className="dashboard-active-status">
                Active
              </strong>
            </div>

          </div>

        </section>


        {/* ================================== */}
        {/* AI CAREER TOOLS */}
        {/* ================================== */}

        <section className="dashboard-workspace">

          <div className="dashboard-section-heading">

            <span className="dashboard-section-label">
              YOUR AI CAREER TOOLS
            </span>

            <h3>Explore Your Workspace</h3>

            <p>
              Analyze your resume, compare job opportunities
              and prepare a stronger professional profile.
            </p>

          </div>


          <div className="dashboard-cards">


            {/* RESUME UPLOAD */}

            <article className="dashboard-card dashboard-upload-card">

              <div className="dashboard-card-icon">
                ↑
              </div>

              <h4>Resume Upload</h4>

              <p>
                Upload PDF, DOCX or DOC files.
                Maximum file size: 5 MB.
              </p>


              <form
                className="dashboard-upload-form"
                onSubmit={handleResumeUpload}
              >

                <label
                  htmlFor="resume-file"
                  className="dashboard-file-label"
                >
                  Choose Resume
                </label>

                <input
                  id="resume-file"
                  className="dashboard-file-input"
                  type="file"
                  accept=".pdf,.docx,.doc"
                  onChange={handleFileChange}
                  disabled={isUploading}
                />

                {selectedFile && (

                  <span className="dashboard-selected-file">
                    {selectedFile.name}
                  </span>

                )}

                <button
                  type="submit"
                  className="dashboard-upload-button"
                  disabled={isUploading || !selectedFile}
                >
                  {isUploading
                    ? 'Analyzing Resume...'
                    : 'Upload & Analyze'}
                </button>

              </form>


              {uploadError && (

                <p
                  className="dashboard-upload-error"
                  role="alert"
                >
                  {uploadError}
                </p>

              )}

            </article>


            {/* RESUME ANALYSIS */}

            <article className="dashboard-card">

              <div className="dashboard-card-icon">
                ✦
              </div>

              <h4>AI Resume Analysis</h4>

              <p>
                Review your professional summary, skills,
                strengths and improvement opportunities.
              </p>

              <span className="dashboard-feature-status">
                {uploadResult
                  ? 'Analysis Complete'
                  : 'Available with Resume Upload'}
              </span>

            </article>


            {/* JOB MATCHING */}

            <article className="dashboard-card">

              <div className="dashboard-card-icon">
                ◎
              </div>

              <h4>Job Description Matching</h4>

              <p>
                Compare your resume with job requirements
                using evidence-based AI matching.
              </p>

              <span className="dashboard-feature-status">
                {jobMatchResult
                  ? 'Matching Complete'
                  : 'Available Now'}
              </span>

            </article>


            {/* SKILL GAP */}

            <article className="dashboard-card">

              <div className="dashboard-card-icon">
                ⌁
              </div>

              <h4>Skill Gap Analysis</h4>

              <p>
                Identify missing skills and discover
                learning recommendations.
              </p>

              <span className="dashboard-coming-soon">
                Coming Soon
              </span>

            </article>

          </div>

        </section>


        {/* ================================== */}
        {/* AI RESUME TAILORING FORM */}
        {/* ================================== */}

        <section
          className="dashboard-matching-panel dashboard-tailoring-panel"
          id="resume-tailoring"
        >
          <div className="dashboard-section-heading">
            <span className="dashboard-section-label">
              VENARIX AI RESUME INTELLIGENCE
            </span>
            <h3>AI Resume Tailoring</h3>
            <p>
              Tailor your resume to a target role using evidence from your
              original resume. Review every suggestion before using it.
            </p>
          </div>

          <form
            className="dashboard-matching-form"
            onSubmit={handleResumeTailoring}
          >
            <div className="dashboard-form-group">
              <label
                htmlFor="tailoring-resume-file"
                className="dashboard-form-label"
              >
                Upload Your Resume
              </label>
              <input
                id="tailoring-resume-file"
                className="dashboard-file-input dashboard-match-file-input"
                type="file"
                accept=".pdf,.docx,.doc"
                onChange={handleTailoringFileChange}
                disabled={isTailoring}
              />
              {tailoringFile && (
                <span className="dashboard-selected-file">
                  Selected: {tailoringFile.name}
                </span>
              )}
              <small className="dashboard-field-hint">
                PDF, DOCX or DOC · Maximum 5 MB
              </small>
            </div>

            <div className="dashboard-form-group">
              <label
                htmlFor="tailoring-job-description"
                className="dashboard-form-label"
              >
                Target Job Description
              </label>
              <textarea
                id="tailoring-job-description"
                className="dashboard-job-description-input"
                placeholder={
                  'Paste the complete job description here...\n\n' +
                  'Include responsibilities, required skills, experience ' +
                  'and preferred qualifications.'
                }
                value={tailoringJobDescription}
                onChange={(event) => {
                  setTailoringJobDescription(event.target.value)
                  setTailoringError('')
                  setTailoringResult(null)
                }}
                rows={10}
                maxLength={20000}
                disabled={isTailoring}
                required
              />
              <div className="dashboard-character-count">
                <span>Minimum 50 characters</span>
                <span>
                  {tailoringJobDescription.length.toLocaleString()} / 20,000
                </span>
              </div>
            </div>

            <button
              type="submit"
              className="dashboard-upload-button dashboard-match-button"
              disabled={
                isTailoring ||
                !tailoringFile ||
                tailoringJobDescription.trim().length < 50
              }
            >
              {isTailoring
                ? 'Generating Tailoring Preview...'
                : 'Generate Tailored Resume Preview'}
            </button>

            {isTailoring && (
              <div className="dashboard-match-progress" role="status">
                <div className="dashboard-loader" />
                <p>
                  VENARIX AI is reviewing your resume and checking supporting
                  evidence. This may take a moment...
                </p>
              </div>
            )}

            {tailoringError && (
              <p className="dashboard-upload-error" role="alert">
                {tailoringError}
              </p>
            )}
          </form>
        </section>


        {/* ================================== */}
        {/* AI RESUME TAILORING PREVIEW */}
        {/* ================================== */}

        {tailoringResult && (
          <section className="dashboard-analysis dashboard-tailoring-results" aria-live="polite">
            <div className="dashboard-analysis-heading">
              <div>
                <span className="dashboard-section-label">
                  EVIDENCE-VERIFIED AI PROPOSAL
                </span>
                <h3>Resume Tailoring Preview</h3>
                <p>
                  {tailoringResult.filename} · Target role:{' '}
                  {tailoringResult.tailoring_preview.target_role || 'Not specified'}
                </p>
              </div>
              <span className="dashboard-analysis-status">
                Evidence Verified
              </span>
            </div>

            <article className="dashboard-analysis-summary">
              <h4>Candidate Details</h4>
              <p><strong>{tailoringPreview?.name.content}</strong></p>
              <ul className="dashboard-tailoring-evidence-list">
                {tailoringPreview?.contact.map((item, index) => (
                  <li key={`contact-${index}`}>{item.content}</li>
                ))}
              </ul>
            </article>

            <div className="dashboard-analysis-grid">
              {tailoringPreview?.sections.map((section, sectionIndex) => (
                <article className="dashboard-analysis-card" key={`section-${sectionIndex}`}>
                  <h4>{section.heading}</h4>
                  {section.paragraphs.map((item, itemIndex) => (
                    <div className="dashboard-tailoring-item" key={`paragraph-${sectionIndex}-${itemIndex}`}>
                      <p>{item.content}</p>
                      <div className="dashboard-tailoring-evidence">
                        <strong>Source evidence</strong>
                        <ul className="dashboard-tailoring-evidence-list">
                          {item.source_evidence.map((evidence, evidenceIndex) => (
                            <li key={`paragraph-evidence-${sectionIndex}-${itemIndex}-${evidenceIndex}`}>{evidence}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ))}
                  {section.bullets.map((item, itemIndex) => (
                    <div className="dashboard-tailoring-item" key={`bullet-${sectionIndex}-${itemIndex}`}>
                      <p>{item.content}</p>
                      <div className="dashboard-tailoring-evidence">
                        <strong>Source evidence</strong>
                        <ul className="dashboard-tailoring-evidence-list">
                          {item.source_evidence.map((evidence, evidenceIndex) => (
                            <li key={`bullet-evidence-${sectionIndex}-${itemIndex}-${evidenceIndex}`}>{evidence}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ))}
                </article>
              )) ?? null}

              {tailoringPreview?.employment_history?.length ? (
                <article className="dashboard-analysis-card">
                  <h4>Professional Experience</h4>
                  {tailoringPreview.employment_history.map((job, jobIndex) => (
                    <div className="dashboard-tailoring-item" key={`employment-${jobIndex}`}>
                      <p>
                        <strong>
                          {[displayEvidence(job.job_title), displayEvidence(job.employer)]
                            .filter(Boolean).join(' | ')}
                        </strong>
                      </p>
                      <p>
                        {[displayEvidence(job.employment_dates), displayEvidence(job.location)]
                          .filter(Boolean).join(' | ')}
                      </p>
                      <ul className="dashboard-tailoring-evidence-list">
                        {job.bullets?.map((bullet, bulletIndex) => (
                          <li key={`employment-${jobIndex}-bullet-${bulletIndex}`}>
                            {bullet.content}
                            {bullet.source_evidence?.length > 0 && (
                              <div className="dashboard-tailoring-evidence">
                                <strong>Source evidence</strong>
                                <ul>
                                  {bullet.source_evidence.map((evidence, evidenceIndex) => (
                                    <li key={`employment-${jobIndex}-${bulletIndex}-evidence-${evidenceIndex}`}>
                                      {evidence}
                                    </li>
                                  ))}
                                </ul>
                              </div>
                            )}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </article>
              ) : null}

              {tailoringPreview?.projects?.length ? (
                <article className="dashboard-analysis-card">
                  <h4>Projects</h4>
                  {tailoringPreview.projects.map((project, projectIndex) => (
                    <div className="dashboard-tailoring-item" key={`project-${projectIndex}`}>
                      <p><strong>{displayEvidence(project.project_name)}</strong></p>
                      <p>{displayEvidence(project.description)}</p>
                      {project.responsibilities?.length > 0 && (
                        <ul className="dashboard-tailoring-evidence-list">
                          {project.responsibilities.map((item, itemIndex) => (
                            <li key={`project-${projectIndex}-responsibility-${itemIndex}`}>
                              {item.content}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </article>
              ) : null}

              {tailoringPreview?.education?.length ? (
                <article className="dashboard-analysis-card">
                  <h4>Education</h4>
                  {tailoringPreview.education.map((item, educationIndex) => (
                    <div className="dashboard-tailoring-item" key={`education-${educationIndex}`}>
                      <p>
                        <strong>
                          {[displayEvidence(item.degree), displayEvidence(item.institution)]
                            .filter(Boolean).join(' | ')}
                        </strong>
                      </p>
                      <p>
                        {[displayEvidence(item.education_dates), displayEvidence(item.location)]
                          .filter(Boolean).join(' | ')}
                      </p>
                    </div>
                  ))}
                </article>
              ) : null}

              <article className="dashboard-analysis-card">
                <h4>Candidate Confirmation Questions</h4>
                {visibleConfirmationQuestions.length > 0 ? (
                  <ul className="dashboard-tailoring-question-list">
                    {visibleConfirmationQuestions.map((question, index) => (
                      <li key={`confirmation-${index}`}>{question}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="dashboard-analysis-empty">
                    No additional confirmation questions are needed based on the documented experience.
                  </p>
                )}
              </article>
            </div>

            <div className="dashboard-analysis-grid dashboard-tailoring-bottom-grid">
              <article className="dashboard-analysis-card">
                <h4>Job Requirements Not Added</h4>
                {visibleRequirementsNotAdded.length > 0 ? (
                  <ul>
                    {visibleRequirementsNotAdded.map((requirement, index) => (
                      <li key={`not-added-${index}`}>{requirement}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="dashboard-analysis-empty">No unsupported requirements were listed.</p>
                )}
              </article>

              <article className="dashboard-analysis-card">
                <h4>Tailoring Notes</h4>
                {tailoringResult.tailoring_preview.tailoring_notes.length > 0 ? (
                  <ul>
                    {tailoringResult.tailoring_preview.tailoring_notes.map(
                      (note, index) => (
                        <li key={`tailoring-note-${index}`}>{note}</li>
                      )
                    )}
                  </ul>
                ) : (
                  <p className="dashboard-analysis-empty">No additional notes.</p>
                )}
              </article>
            </div>

            <div className="dashboard-tailoring-decision">
              <div>
                <h4>Review this proposal</h4>
                <p>
                  Approve to save your decision in VENARIX, then download the
                  approved Word document after a 5-second wait. Or decline to
                  request a new proposal from your original resume and job description.
                </p>
              </div>
              <div className="dashboard-tailoring-actions">
                <button
                  type="button"
                  className="dashboard-download-button"
                  onClick={handleDownloadTailoredResume}
                  disabled={isDownloadingTailored || isTailoring || !originalResumeText.trim()}
                >
                  {isDownloadingTailored
                    ? 'Saving approval — download starts 5 seconds after confirmation...'
                    : 'Approve & Download DOCX'}
                </button>
                <button
                  type="button"
                  className="dashboard-regenerate-button"
                  onClick={handleDeclineAndRegenerate}
                  disabled={isTailoring || isDownloadingTailored}
                >
                  Decline & Generate New Version
                </button>
              </div>
              {tailoredDownloadSuccess && (
                <p className="dashboard-report-success" role="status">
                  Your Word document has been generated and downloaded.
                </p>
              )}
              {tailoredDownloadError && (
                <p className="dashboard-upload-error" role="alert">
                  {tailoredDownloadError}
                </p>
              )}
            </div>

            <p className="dashboard-report-note">
              This is an AI-generated proposal. Review all content and verify
              every claim before using it. The downloaded document includes the
              generated proposal sections, employment history, projects, and
              education returned by the tailoring service.
            </p>
          </section>
        )}


        {/* ================================== */}
        {/* JOB DESCRIPTION MATCHING FORM */}
        {/* ================================== */}

        <section
          className="dashboard-matching-panel"
          id="job-matching"
        >

          <div className="dashboard-section-heading">

            <span className="dashboard-section-label">
              GEMINI AI CAREER INTELLIGENCE
            </span>

            <h3>Job Description Matching</h3>

            <p>
              Upload your resume and paste the target job description
              to evaluate your professional alignment.
            </p>

          </div>


          <form
            className="dashboard-matching-form"
            onSubmit={handleJobMatch}
          >

            {/* RESUME FILE */}

            <div className="dashboard-form-group">

              <label
                htmlFor="job-match-file"
                className="dashboard-form-label"
              >
                Select Resume
              </label>

              <input
                id="job-match-file"
                className="dashboard-file-input dashboard-match-file-input"
                type="file"
                accept=".pdf,.docx,.doc"
                onChange={handleMatchFileChange}
                disabled={isMatching}
              />

              {matchFile && (

                <span className="dashboard-selected-file">
                  Selected: {matchFile.name}
                </span>

              )}

              <small className="dashboard-field-hint">
                PDF, DOCX or DOC · Maximum 5 MB
              </small>

            </div>


            {/* JOB DESCRIPTION */}

            <div className="dashboard-form-group">

              <label
                htmlFor="job-description"
                className="dashboard-form-label"
              >
                Target Job Description
              </label>

              <textarea
                id="job-description"
                className="dashboard-job-description-input"
                placeholder={
                  'Paste the complete job description here...\n\n' +
                  'Include responsibilities, required skills, ' +
                  'experience and preferred qualifications.'
                }
                value={jobDescription}
                onChange={handleJobDescriptionChange}
                rows={10}
                maxLength={20000}
                disabled={isMatching}
                required
              />

              <div className="dashboard-character-count">

                <span>
                  Minimum 50 characters
                </span>

                <span>
                  {jobDescription.length.toLocaleString()} / 20,000
                </span>

              </div>

            </div>


            {/* MATCH BUTTON */}

            <button
              type="submit"
              className="dashboard-upload-button dashboard-match-button"
              disabled={
                isMatching ||
                !matchFile ||
                jobDescription.trim().length < 50
              }
            >

              {isMatching
                ? 'Analyzing Job Match...'
                : 'Compare Resume with Job'}

            </button>


            {isMatching && (

              <div
                className="dashboard-match-progress"
                role="status"
              >

                <div className="dashboard-loader" />

                <p>
                  Gemini is evaluating resume evidence
                  against the job requirements...
                </p>

              </div>

            )}


            {matchError && (

              <p
                className="dashboard-upload-error"
                role="alert"
              >
                {matchError}
              </p>

            )}

          </form>

        </section>


        {/* ================================== */}
        {/* CONCISE JOB MATCH SUMMARY */}
        {/* ================================== */}

        {jobMatch && jobMatchResult && (

          <section
            className="dashboard-match-results"
            aria-live="polite"
          >

            <div className="dashboard-analysis-heading">

              <div>

                <span className="dashboard-section-label">
                  VENARIX AI CAREER INTELLIGENCE
                </span>

                <h3>Job Matching Completed</h3>

                <p>
                  {jobMatchResult.filename}
                </p>

              </div>

              <span className="dashboard-analysis-status">
                Analysis Complete
              </span>

            </div>


            {/* MATCH SCORE */}

            <article className="dashboard-match-score-card">

              <div className="dashboard-match-score-top">

                <div>

                  <span className="dashboard-section-label">
                    ESTIMATED PROFESSIONAL MATCH
                  </span>

                  <h4>Resume-to-Job Match Score</h4>

                </div>

                <div className="dashboard-match-score-value">
                  {jobMatch.estimated_match_score}%
                </div>

              </div>


              <div className="dashboard-match-score-track">

                <div
                  className="dashboard-match-score-fill"
                  style={{
                    width: `${jobMatch.estimated_match_score}%`,
                  }}
                />

              </div>


              <p className="dashboard-match-score-explanation">
                {jobMatch.overall_match_assessment}
              </p>

              <small className="dashboard-field-hint">
                This is an evidence-based estimated match score,
                not a guaranteed ATS score or hiring prediction.
              </small>

            </article>


            {/* REQUIREMENT COUNTS */}

            <div className="dashboard-match-summary-grid">

              <article className="dashboard-match-summary-card">

                <span className="dashboard-summary-number summary-matched">
                  {matchedCount}
                </span>

                <h4>Matched Requirements</h4>

                <p>
                  Supported by verified resume evidence.
                </p>

              </article>


              <article className="dashboard-match-summary-card">

                <span className="dashboard-summary-number summary-partial">
                  {partiallyMatchedCount}
                </span>

                <h4>Partially Matched</h4>

                <p>
                  Related evidence exists, but needs confirmation.
                </p>

              </article>


              <article className="dashboard-match-summary-card">

                <span className="dashboard-summary-number summary-missing">
                  {notEvidencedCount}
                </span>

                <h4>Not Evidenced</h4>

                <p>
                  Not demonstrated in the supplied resume.
                </p>

              </article>

            </div>


            {/* DOWNLOAD REPORT CARD */}

            <article className="dashboard-report-card">

              <div className="dashboard-report-icon">
                <span>DOCX</span>
              </div>

              <div className="dashboard-report-content">

                <span className="dashboard-section-label">
                  YOUR DETAILED REPORT IS READY
                </span>

                <h4>Download Job Match Report</h4>

                <p>
                  Your Word report contains the complete requirement
                  assessment, resume evidence, logistical considerations,
                  relevant experience, improvement recommendations
                  and interview preparation topics.
                </p>

                <small>
                  Editable Microsoft Word document · Generated on demand
                </small>

              </div>


              <div className="dashboard-report-action">

                <button
                  type="button"
                  className="dashboard-download-button"
                  onClick={handleDownloadReport}
                  disabled={isDownloadingReport}
                >

                  {isDownloadingReport
                    ? 'Generating Report...'
                    : 'Download Word Report'}

                </button>

                {reportDownloadSuccess && (

                  <span className="dashboard-report-success" role="status">
                    Report downloaded successfully.
                  </span>

                )}

                {reportDownloadError && (

                  <span className="dashboard-upload-error" role="alert">
                    {reportDownloadError}
                  </span>

                )}

              </div>

            </article>


            <p className="dashboard-report-note">
              The full assessment is provided in the downloadable report
              so you can review, edit and share it conveniently.
            </p>

          </section>

        )}


        {/* ================================== */}
        {/* RESUME ANALYSIS RESULTS */}
        {/* ================================== */}

        {analysis && uploadResult && (

          <section
            className="dashboard-analysis"
            aria-live="polite"
          >

            <div className="dashboard-analysis-heading">

              <div>

                <span className="dashboard-section-label">
                  GEMINI AI INSIGHTS
                </span>

                <h3>Resume Analysis Results</h3>

                <p>
                  {uploadResult.filename}
                  {' · '}
                  {uploadResult.character_count.toLocaleString()}
                  {' extracted characters'}
                </p>

              </div>

              <span className="dashboard-analysis-status">
                Analysis Complete
              </span>

            </div>


            <article className="dashboard-analysis-summary">

              <h4>Overall Assessment</h4>

              <p>
                {analysis.overall_assessment}
              </p>

              <h4>Professional Summary</h4>

              <p>
                {analysis.professional_summary}
              </p>

            </article>


            <div className="dashboard-analysis-grid">

              {analysisSections.map((section) => (

                <article
                  className="dashboard-analysis-card"
                  key={section.title}
                >

                  <h4>{section.title}</h4>

                  {section.items.length > 0 ? (

                    <ul>
                      {section.items.map((item, index) => (

                        <li key={`${section.title}-${index}`}>
                          {item}
                        </li>

                      ))}
                    </ul>

                  ) : (

                    <p className="dashboard-analysis-empty">
                      No items identified.
                    </p>

                  )}

                </article>

              ))}

            </div>

          </section>

        )}


        {/* ================================== */}
        {/* ACCOUNT SECURITY */}
        {/* ================================== */}

        <section className="dashboard-security">

          <div>

            <h3>Account Security</h3>

            <p>
              Keep your account secure by updating
              your password regularly.
            </p>

          </div>

          <Link to="/change-password">
            Change Password →
          </Link>

        </section>

      </section>


      {/* ================================== */}
      {/* FOOTER */}
      {/* ================================== */}

      <footer className="dashboard-footer">

        VENARIX AI · Your Potential. Intelligently Unlocked.

      </footer>

    </main>
  )
}

export default Dashboard
