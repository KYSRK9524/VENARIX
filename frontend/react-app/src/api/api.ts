
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "");


// ==========================================
// STEP 1: API INTERFACES
// ==========================================

export interface RegisterRequest {
  full_name: string;
  email: string;
  password: string;
}

export interface UserResponse {
  id: string;
  full_name: string;
  email: string;
  created_at: string;
  status_flag: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface ChangePasswordRequest {
  current_password: string;
  new_password: string;
}

export interface ChangePasswordResponse {
  message: string;
}


// ==========================================
// STEP 2: RESUME ANALYSIS TYPES
// ==========================================

export interface ResumeAnalysis {
  overall_assessment: string;
  professional_summary: string;
  technical_skills: string[];
  key_strengths: string[];
  experience_highlights: string[];
  improvement_areas: string[];
  recommendations: string[];
  missing_information: string[];
}

export interface ResumeUploadResponse {
  message: string;
  filename: string;
  extracted_text: string;
  character_count: number;
  analysis: ResumeAnalysis;
}


// ==========================================
// STEP 3: JOB MATCHING TYPES
// ==========================================

export type RequirementPriority =
  | "required"
  | "preferred"
  | "logistical";

export type RequirementStatus =
  | "matched"
  | "partially_matched"
  | "not_evidenced";

export interface RequirementAssessment {
  requirement: string;
  priority: RequirementPriority;
  status: RequirementStatus;
  resume_evidence: string;
  explanation: string;
}

export interface JobDescriptionMatch {
  estimated_match_score: number;
  scoring_method: string;
  overall_match_assessment: string;

  matched_requirements: string[];
  partially_matched_requirements: string[];
  not_evidenced_requirements: string[];

  logistical_considerations: RequirementAssessment[];
  requirement_assessments: RequirementAssessment[];

  relevant_experience: string[];
  strengths_for_role: string[];
  improvement_recommendations: string[];
  interview_preparation: string[];
}

export interface JobMatchResponse {
  message: string;
  filename: string;
  resume_character_count: number;
  job_description_character_count: number;
  match: JobDescriptionMatch;
}


// ==========================================
// STEP 4: COMMON ERROR HANDLING
// ==========================================

async function getApiErrorMessage(
  response: Response,
  fallbackMessage: string
): Promise<string> {

  const errorData = await response
    .json()
    .catch(() => ({}));

  return (
    errorData.detail ||
    `${fallbackMessage} (${response.status})`
  );
}


// ==========================================
// STEP 5: REGISTER USER
// ==========================================

export async function registerUser(
  userData: RegisterRequest
): Promise<UserResponse> {

  const response = await fetch(
    `${API_BASE_URL}/auth/register`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(userData),
    }
  );

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Registration failed"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 6: LOGIN USER
// ==========================================

export async function loginUser(
  loginData: LoginRequest
): Promise<LoginResponse> {

  const response = await fetch(
    `${API_BASE_URL}/auth/login`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(loginData),
    }
  );

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Login failed"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 7: CLEAR AUTHENTICATION SESSION
// ==========================================

export function clearAuthSession(): void {

  sessionStorage.removeItem(
    "venarix_access_token"
  );

  sessionStorage.removeItem(
    "venarix_token_expires_at"
  );
}


// ==========================================
// STEP 8: GET VALID ACCESS TOKEN
// ==========================================

function getValidAccessToken(): string {

  const accessToken = sessionStorage.getItem(
    "venarix_access_token"
  );

  if (!accessToken) {
    throw new Error(
      "Please log in to continue."
    );
  }

  const expiresAt = sessionStorage.getItem(
    "venarix_token_expires_at"
  );

  if (
    expiresAt &&
    Date.now() >= Number(expiresAt)
  ) {

    clearAuthSession();

    throw new Error(
      "Your session has expired. Please log in again."
    );
  }

  return accessToken;
}


// ==========================================
// STEP 9: CHANGE PASSWORD
// ==========================================

export async function changePassword(
  passwordData: ChangePasswordRequest
): Promise<ChangePasswordResponse> {

  const accessToken = getValidAccessToken();

  const response = await fetch(
    `${API_BASE_URL}/auth/change-password`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${accessToken}`,
      },
      body: JSON.stringify(passwordData),
    }
  );

  if (response.status === 401) {
    clearAuthSession();
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Password change failed"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 10: GET CURRENT USER
// ==========================================

export async function getCurrentUser(): Promise<UserResponse> {

  const accessToken = getValidAccessToken();

  const response = await fetch(
    `${API_BASE_URL}/auth/me`,
    {
      method: "GET",
      headers: {
        "Authorization": `Bearer ${accessToken}`,
      },
    }
  );

  if (response.status === 401) {
    clearAuthSession();

    throw new Error(
      "Your session has expired. Please log in again."
    );
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Unable to retrieve profile"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 11: VALIDATE RESUME FILE
// ==========================================

function validateResumeFile(file: File): void {

  const allowedExtensions = [
    ".pdf",
    ".docx",
    ".doc",
  ];

  const fileName = file.name.toLowerCase();

  const hasAllowedExtension = allowedExtensions.some(
    (extension) => fileName.endsWith(extension)
  );

  if (!hasAllowedExtension) {
    throw new Error(
      "Unsupported file format. Please upload PDF, DOCX or DOC."
    );
  }

  const maxFileSizeBytes = 5 * 1024 * 1024;

  if (file.size > maxFileSizeBytes) {
    throw new Error(
      "The resume is larger than 5 MB. Please choose a smaller file."
    );
  }

  if (file.size === 0) {
    throw new Error(
      "The selected resume file is empty."
    );
  }
}


// ==========================================
// STEP 12: UPLOAD RESUME AND ANALYZE
// ==========================================

export async function uploadResume(
  file: File
): Promise<ResumeUploadResponse> {

  validateResumeFile(file);

  const accessToken = getValidAccessToken();

  const formData = new FormData();

  formData.append("file", file);

  let response: Response;

  try {

    response = await fetch(
      `${API_BASE_URL}/resumes/upload`,
      {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${accessToken}`,
        },
        body: formData,
      }
    );

  } catch {

    throw new Error(
      "Unable to reach VENARIX AI. Check that the backend server is running."
    );
  }

  if (response.status === 401) {
    clearAuthSession();
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Resume upload failed"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 13: MATCH RESUME TO JOB
// ==========================================

export async function matchResumeToJob(
  file: File,
  jobDescription: string
): Promise<JobMatchResponse> {

  validateResumeFile(file);

  const cleanJobDescription = jobDescription.trim();

  if (!cleanJobDescription) {
    throw new Error(
      "Please enter a job description."
    );
  }

  if (cleanJobDescription.length < 50) {
    throw new Error(
      "Please provide a complete job description containing at least 50 characters."
    );
  }

  if (cleanJobDescription.length > 20000) {
    throw new Error(
      "Job description cannot exceed 20,000 characters."
    );
  }

  const accessToken = getValidAccessToken();

  const formData = new FormData();

  formData.append("file", file);
  formData.append("job_description", cleanJobDescription);

  let response: Response;

  try {

    response = await fetch(
      `${API_BASE_URL}/resumes/match-job`,
      {
        method: "POST",
        headers: {
          "Authorization": `Bearer ${accessToken}`,
        },
        body: formData,
      }
    );

  } catch {

    throw new Error(
      "Unable to reach VENARIX AI. Check that the backend server is running."
    );
  }

  if (response.status === 401) {
    clearAuthSession();
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Job matching failed"
      )
    );
  }

  return response.json();
}


// ==========================================
// STEP 14: DOWNLOAD JOB MATCH WORD REPORT
// ==========================================

export async function downloadJobMatchReport(
  reportData: JobMatchResponse
): Promise<void> {

  const accessToken = getValidAccessToken();

  const requestBody = {
    filename: reportData.filename,
    match: reportData.match,
  };

  let response: Response;

  try {

    response = await fetch(
      `${API_BASE_URL}/resumes/match-job/report`,
      {
        method: "POST",

        headers: {
          "Authorization": `Bearer ${accessToken}`,
          "Content-Type": "application/json",
        },

        body: JSON.stringify(requestBody),
      }
    );

  } catch {

    throw new Error(
      "Unable to reach VENARIX AI. Check that the backend server is running."
    );
  }

  if (response.status === 401) {
    clearAuthSession();
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Unable to generate the Word report"
      )
    );
  }

  const contentType = response.headers.get(
    "content-type"
  );

  if (
    contentType &&
    !contentType.includes(
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
  ) {
    throw new Error(
      "The server returned an unexpected report format."
    );
  }

  const reportBlob = await response.blob();

  if (reportBlob.size === 0) {
    throw new Error(
      "The generated Word report is empty."
    );
  }

  // Create a temporary browser download URL.
  const downloadUrl = URL.createObjectURL(
    reportBlob
  );

  const downloadLink = document.createElement("a");

  downloadLink.href = downloadUrl;

  downloadLink.download = "VENARIX_Job_Match_Report.docx";

  document.body.appendChild(downloadLink);

  downloadLink.click();

  document.body.removeChild(downloadLink);

  // Release the temporary browser URL.
  URL.revokeObjectURL(downloadUrl);
}
// ==========================================
// STEP 15: RESUME TAILORING TYPES
// ==========================================

/**
 * Every generated resume item must retain its supporting source evidence.
 * The candidate reviews each item before it can become part of the final resume.
 */
export interface EvidenceBackedText {
  content: string;
  source_evidence: string[];
}

export interface ATSResumeSection {
  heading: string;
  paragraphs: EvidenceBackedText[];
  bullets: EvidenceBackedText[];
}

export interface ResumeEmploymentEntry {
  job_title: EvidenceBackedText | null;
  employer: EvidenceBackedText | null;
  employment_dates: EvidenceBackedText | null;
  location: EvidenceBackedText | null;
  bullets: EvidenceBackedText[];
}

export interface ResumeProjectEntry {
  project_name: EvidenceBackedText | null;
  description: EvidenceBackedText | null;
  responsibilities: EvidenceBackedText[];
}

export interface ResumeEducationEntry {
  degree: EvidenceBackedText | null;
  institution: EvidenceBackedText | null;
  education_dates: EvidenceBackedText | null;
  location: EvidenceBackedText | null;
}

export interface ResumeTailoringDraft {
  target_role: string;
  name: EvidenceBackedText;
  contact: EvidenceBackedText[];
  sections: ATSResumeSection[];
  employment_history: ResumeEmploymentEntry[];
  projects: ResumeProjectEntry[];
  education: ResumeEducationEntry[];
  candidate_confirmation_questions: string[];
  job_requirements_not_added: string[];
  tailoring_notes: string[];
}

export interface ResumeTailoringResponse {
  message: string;
  draft_id: string;
  status: string;
  filename: string;
  resume_character_count: number;
  job_description_character_count: number;
  tailoring_preview: ResumeTailoringDraft;
}

export type TailoringDecision = "approved" | "rejected";

export interface TailoringDraftReviewRequest {
  edits?: Record<string, unknown>;
  decisions: Record<string, TailoringDecision>;
  candidate_notes?: string;
}

export interface TailoringDraftReviewResponse {
  message: string;
  status?: string;
  review?: Record<string, unknown>;
}

export interface TailoringDraftSummary {
  id: string;
  original_filename: string;
  target_role: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export async function tailorResumeToJob(
  file: File,
  jobDescription: string
): Promise<ResumeTailoringResponse> {
  validateResumeFile(file);

  const cleanJobDescription = jobDescription.trim();

  if (!cleanJobDescription) {
    throw new Error("Please enter a job description.");
  }

  if (cleanJobDescription.length < 50) {
    throw new Error(
      "Please provide a complete job description containing at least 50 characters."
    );
  }

  if (cleanJobDescription.length > 20000) {
    throw new Error("Job description cannot exceed 20,000 characters.");
  }

  const token = getValidAccessToken();
  const formData = new FormData();

  formData.append("file", file);
  formData.append("job_description", cleanJobDescription);

  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}/resumes/tailor`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
      body: formData,
    });
  } catch {
    throw new Error(
      "Unable to reach VENARIX AI. Check that the backend server is running."
    );
  }

  if (response.status === 401) {
    clearAuthSession();
  }

  if (!response.ok) {
    throw new Error(
      await getApiErrorMessage(
        response,
        "Unable to generate resume tailoring preview."
      )
    );
  }

  return (await response.json()) as ResumeTailoringResponse;
}


// ==========================================
// STEP 16: FORMAL RESUME APPROVAL + DOWNLOAD
// ==========================================

export async function saveTailoringDraftReview(
  draftId: string,
  decisions: Record<string, TailoringDecision>
): Promise<TailoringDraftReviewResponse> {
  const token = getValidAccessToken();
  let response: Response;

  try {
    response = await fetch(
      `${API_BASE_URL}/resumes/tailoring-drafts/${encodeURIComponent(draftId)}`,
      {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ decisions }),
      }
    );
  } catch {
    throw new Error("Unable to reach VENARIX AI while saving your review.");
  }

  if (response.status === 401) clearAuthSession();
  if (!response.ok) {
    throw new Error(await getApiErrorMessage(response, "Unable to save resume review."));
  }
  return (await response.json()) as TailoringDraftReviewResponse;
}

export interface TailoringApprovalResponse {
  message: string;
  draft_id: string;
  target_role: string;
  status: string;
  approved_at: string;
}

export async function approveTailoringDraft(
  draftId: string
): Promise<TailoringApprovalResponse> {
  const token = getValidAccessToken();
  let response: Response;

  try {
    response = await fetch(
      `${API_BASE_URL}/resumes/tailoring-drafts/${encodeURIComponent(draftId)}/approve`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }
    );
  } catch {
    throw new Error("Unable to reach VENARIX AI while approving the resume.");
  }

  if (response.status === 401) clearAuthSession();
  if (!response.ok) {
    throw new Error(await getApiErrorMessage(response, "Resume approval failed."));
  }
  return (await response.json()) as TailoringApprovalResponse;
}

export async function downloadApprovedTailoringDocx(
  draftId: string
): Promise<Blob> {
  const token = getValidAccessToken();
  let response: Response;

  try {
    response = await fetch(
      `${API_BASE_URL}/resumes/tailoring-drafts/${encodeURIComponent(draftId)}/download/docx`,
      {
        method: "GET",
        headers: { Authorization: `Bearer ${token}` },
      }
    );
  } catch {
    throw new Error("Unable to reach VENARIX AI while downloading the approved resume.");
  }

  if (response.status === 401) clearAuthSession();
  if (!response.ok) {
    throw new Error(await getApiErrorMessage(response, "Unable to download the approved DOCX."));
  }

  const blob = await response.blob();
  if (!blob.size) throw new Error("The approved DOCX download was empty.");
  return blob;
}
