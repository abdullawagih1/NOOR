import {
  FINDING_SEVERITY_DISPLAY,
  FINDING_STATUS_DISPLAY,
  PIPELINE_RUN_STATUS_DISPLAY,
  createSeverityBadge,
  createStatusBadge,
  type StatusDisplay,
} from "@/lib/ui/status-badge";
import type { OcrRequestStatus, OcrRunStatus, OcrReviewStatus, OcrPageReviewStatus, OcrFindingSeverity, OcrFindingStatus, OcrFindingType } from "@/lib/ocr/queries";

const REQUEST_STATUS_DISPLAY: Record<OcrRequestStatus, StatusDisplay> = {
  created: { state: "inactive", label: "Created" },
  queued: { state: "queued", label: "Queued" },
  processing: { state: "processing", label: "Processing" },
  awaiting_review: { state: "underReview", label: "Awaiting Review" },
  accepted: { state: "verified", label: "Accepted" },
  accepted_with_warnings: { state: "warning", label: "Accepted With Warnings" },
  reprocessing_required: { state: "reprocessingRequired", label: "Reprocessing Required" },
  rejected: { state: "critical", label: "Rejected" },
  cancelled: { state: "withdrawn", label: "Cancelled" },
  invalidated: { state: "withdrawn", label: "Invalidated" },
};

export const OcrRequestStatusBadge = createStatusBadge(REQUEST_STATUS_DISPLAY);

const RUN_STATUS_DISPLAY: Record<OcrRunStatus, StatusDisplay> = PIPELINE_RUN_STATUS_DISPLAY;

export const OcrRunStatusBadge = createStatusBadge(RUN_STATUS_DISPLAY);

const REVIEW_STATUS_DISPLAY: Record<OcrReviewStatus, StatusDisplay> = {
  pending_review: { state: "inactive", label: "Pending Review" },
  in_review: { state: "processing", label: "In Review" },
  accepted: { state: "verified", label: "Accepted" },
  accepted_with_warnings: { state: "warning", label: "Accepted With Warnings" },
  reprocessing_required: { state: "reprocessingRequired", label: "Reprocessing Required" },
  rejected: { state: "critical", label: "Rejected" },
  invalidated: { state: "withdrawn", label: "Invalidated" },
};

export const OcrReviewStatusBadge = createStatusBadge(REVIEW_STATUS_DISPLAY);

const PAGE_REVIEW_STATUS_DISPLAY: Record<OcrPageReviewStatus, StatusDisplay> = {
  unreviewed: { state: "inactive", label: "Unreviewed" },
  accepted: { state: "verified", label: "Accepted" },
  accepted_with_warnings: { state: "warning", label: "Accepted With Warnings" },
  reprocessing_required: { state: "reprocessingRequired", label: "Reprocessing Required" },
  rejected: { state: "critical", label: "Rejected" },
};

export const OcrPageReviewStatusBadge = createStatusBadge(PAGE_REVIEW_STATUS_DISPLAY);

export const OcrFindingSeverityBadge = createSeverityBadge<OcrFindingSeverity>(FINDING_SEVERITY_DISPLAY);

export const OcrFindingStatusBadge = createStatusBadge<OcrFindingStatus>(FINDING_STATUS_DISPLAY);

export const OCR_FINDING_TYPE_LABELS: Record<OcrFindingType, string> = {
  missing_text: "Missing text",
  partial_text: "Partial text",
  incorrect_reading_order: "Incorrect reading order",
  garbled_characters: "Garbled characters",
  arabic_recognition_issue: "Arabic recognition issue",
  english_recognition_issue: "English recognition issue",
  mixed_language_issue: "Mixed-language issue",
  punctuation_loss: "Punctuation loss",
  number_recognition_issue: "Number recognition issue",
  table_structure_loss: "Table structure loss",
  header_footer_noise: "Header/footer noise",
  duplicate_text: "Duplicate text",
  low_confidence: "Low confidence",
  page_segmentation_issue: "Page segmentation issue",
  rotation_issue: "Rotation issue",
  unexpected_content: "Unexpected content",
  provider_error: "Provider error",
  other: "Other",
};

export const OCR_TECHNICAL_REVIEW_CHECKLIST = [
  "Recognized text is present where expected",
  "Arabic text is readable and correctly shaped",
  "English text is readable",
  "Mixed-language direction is acceptable",
  "Reading order matches the original page",
  "No garbled or nonsensical characters",
  "Numbers and punctuation are preserved",
  "Tables are not materially misrepresented as running text",
  "Headers/footers do not overwhelm recognized content",
  "Provider confidence, where shown, is technical metadata only — not a clinical or evidence-quality signal",
] as const;
