import {
  FINDING_SEVERITY_DISPLAY,
  FINDING_STATUS_DISPLAY,
  createSeverityBadge,
  createStatusBadge,
  type StatusDisplay,
} from "@/lib/ui/status-badge";
import type {
  ExtractionReviewStatus,
  ExtractionFindingSeverity,
  ExtractionFindingStatus,
  ExtractionPageReviewStatus,
  ExtractionFindingType,
} from "@/lib/extraction-review/queries";

const REVIEW_STATUS_DISPLAY: Record<ExtractionReviewStatus, StatusDisplay> = {
  pending_review: { state: "inactive", label: "Pending Review" },
  in_review: { state: "processing", label: "In Review" },
  accepted: { state: "verified", label: "Accepted" },
  accepted_with_warnings: { state: "warning", label: "Accepted With Warnings" },
  ocr_required: { state: "ocrRequired", label: "OCR Required" },
  reprocessing_required: { state: "reprocessingRequired", label: "Reprocessing Required" },
  rejected: { state: "critical", label: "Rejected" },
  invalidated: { state: "withdrawn", label: "Invalidated" },
};

export const ExtractionReviewStatusBadge = createStatusBadge(REVIEW_STATUS_DISPLAY);

export const ExtractionFindingSeverityBadge = createSeverityBadge<ExtractionFindingSeverity>(FINDING_SEVERITY_DISPLAY);

export const ExtractionFindingStatusBadge = createStatusBadge<ExtractionFindingStatus>(FINDING_STATUS_DISPLAY);

const PAGE_REVIEW_STATUS_DISPLAY: Record<ExtractionPageReviewStatus, StatusDisplay> = {
  unreviewed: { state: "inactive", label: "Unreviewed" },
  reviewed_clear: { state: "verified", label: "Reviewed — Clear" },
  reviewed_with_findings: { state: "warning", label: "Reviewed — Findings" },
  ocr_candidate: { state: "underReview", label: "OCR Candidate" },
  reprocessing_candidate: { state: "underReview", label: "Reprocessing Candidate" },
};

export const ExtractionPageReviewStatusBadge = createStatusBadge(PAGE_REVIEW_STATUS_DISPLAY);

export const FINDING_TYPE_LABELS: Record<ExtractionFindingType, string> = {
  missing_text: "Missing text",
  partial_text: "Partial text",
  incorrect_reading_order: "Incorrect reading order",
  multi_column_order_issue: "Multi-column order issue",
  garbled_characters: "Garbled characters",
  unicode_normalization_issue: "Unicode normalization issue",
  arabic_shaping_issue: "Arabic shaping issue",
  arabic_direction_issue: "Arabic direction issue",
  mixed_language_direction_issue: "Mixed-language direction issue",
  rotation_issue: "Rotation issue",
  unexpected_blank_page: "Unexpected blank page",
  image_only_page: "Image-only page",
  suspected_scanned_page: "Suspected scanned page",
  table_structure_loss: "Table structure loss",
  figure_caption_loss: "Figure/caption loss",
  footnote_loss: "Footnote loss",
  header_footer_noise: "Header/footer noise",
  duplicate_text: "Duplicate text",
  missing_page: "Missing page",
  page_number_mismatch: "Page number mismatch",
  metadata_mismatch: "Metadata mismatch",
  source_integrity_concern: "Source integrity concern",
  other: "Other",
};

export const TECHNICAL_REVIEW_CHECKLIST = [
  "Source document opens correctly",
  "Page count matches",
  "Page order is correct",
  "Text is present where expected",
  "Arabic text is readable",
  "English text is readable",
  "Mixed-language direction is acceptable",
  "Rotated pages are handled",
  "Multi-column reading order is acceptable",
  "Tables and footnotes are not materially misleading",
  "Headers and footers do not overwhelm content",
  "No unexpected missing pages",
  "No unexpected duplicate text",
] as const;
