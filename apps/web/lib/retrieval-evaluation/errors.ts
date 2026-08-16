/**
 * Typed error surface for retrieval-evaluation RPC calls (migrations
 * 0014/0015, ADR 0015) — see apps/web/lib/errors/postgrest.ts for the shared
 * class shape, matching, and the common
 * permission-denied/not-found/invalid-value/unknown cases.
 */
import {
  DomainError,
  INVALID_VALUE_RULE,
  NOT_FOUND_RULE,
  PERMISSION_DENIED_RULE,
  createErrorMapper,
  extendRule,
  type ErrorRule,
} from "@/lib/errors/postgrest";

export class RetrievalEvaluationError extends DomainError {
  constructor(message: string, code = "retrieval_evaluation_error") {
    super("RetrievalEvaluationError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  extendRule(PERMISSION_DENIED_RULE, ["authentication required"]),
  {
    code: "self_review_blocked",
    message:
      "You created this dataset, so you cannot also review it for freezing — the two-person rule requires a different reviewer.",
    messageIncludes: ["cannot review their own dataset"],
  },
  {
    code: "review_required",
    message: "This dataset must be reviewed by someone other than its creator before it can be frozen.",
    messageIncludes: ["must be reviewed by someone other than its creator"],
  },
  {
    code: "corpus_item_required",
    message: "A dataset needs at least one corpus item before it can be submitted for review.",
    messageIncludes: ["at least one corpus item"],
  },
  {
    code: "active_query_required",
    message: "A dataset needs at least one active query before it can be submitted for review.",
    messageIncludes: ["at least one active query"],
  },
  {
    code: "judgment_coverage_incomplete",
    message:
      "One or more queries have no relevant (grade 2 or 3) judgment yet — every active, non-negative-control query needs one before freezing.",
    messageIncludes: ["no relevant (grade >= 2) judgment"],
  },
  {
    code: "negative_control_false_positive",
    message:
      "A negative-control query has a positive relevance judgment — negative controls must have no relevant judgment before freezing.",
    messageIncludes: ["negative-control queries have a positive relevance judgment"],
  },
  {
    code: "dataset_not_frozen",
    message: "An evaluation run requires a frozen dataset.",
    messageIncludes: ["requires a frozen dataset", "require a frozen dataset"],
  },
  {
    code: "dataset_not_frozen",
    message: "Query embeddings require a frozen dataset.",
    messageIncludes: ["query_embedding_dataset_not_frozen"],
  },
  {
    code: "embedding_configuration_not_approved",
    message: "No approved embedding configuration exists. Contact an administrator.",
    messageIncludes: ["embedding_configuration_not_approved"],
  },
  {
    code: "dataset_embedding_gap",
    message:
      "One or more corpus items in this dataset do not yet have a succeeded chunk embedding at the approved configuration — generate embeddings for the source documents first.",
    messageIncludes: ["dataset_embedding_gap"],
  },
  {
    code: "query_embedding_coverage_incomplete",
    message:
      "One or more active queries do not yet have a succeeded query embedding — generate query embeddings for this dataset first.",
    messageIncludes: ["query_embedding_coverage_incomplete"],
  },
  {
    code: "not_embedding_ready",
    message: "A corpus item is no longer embedding-ready — remove it before submitting for review or freezing.",
    messageIncludes: ["no longer embedding-ready"],
  },
  {
    code: "not_embedding_ready",
    message: "That chunk is not currently embedding-ready and cannot be added as a corpus item.",
    messageIncludes: ["is not currently embedding-ready"],
  },
  {
    code: "dataset_no_longer_frozen",
    message: "This dataset is no longer frozen — its evaluation runs are no longer valid.",
    messageIncludes: ["no longer frozen"],
  },
  {
    code: "invalid_relevance_grade",
    message: "A relevance grade must be 0, 1, 2, or 3.",
    messageIncludes: ["must be 0, 1, 2, or 3"],
  },
  {
    code: "not_draft",
    message: "This can only be changed while the dataset is a draft.",
    messageIncludes: [
      "can only be edited while draft",
      "can only be added while the dataset is draft",
      "can only be removed while the dataset is draft",
    ],
  },
  {
    code: "not_draft",
    message: "Only a draft dataset can be submitted for review.",
    messageIncludes: ["only a draft dataset can be submitted for review"],
  },
  {
    code: "not_ready_for_review",
    message: "Only a dataset that is ready for review can be returned to draft.",
    messageIncludes: ["only a ready_for_review dataset can return to draft"],
  },
  {
    code: "not_ready_for_review",
    message: "Only a dataset that is ready for review can be marked reviewed.",
    messageIncludes: ["only a ready_for_review dataset can be marked reviewed"],
  },
  {
    code: "not_ready_for_review",
    message: "A dataset can only be frozen once it is ready for review and has been reviewed.",
    messageIncludes: ["a dataset can only be frozen from ready_for_review"],
  },
  {
    code: "not_frozen",
    message: "Only a frozen dataset can be archived.",
    messageIncludes: ["only a frozen dataset can be archived"],
  },
  {
    code: "not_draft",
    message: "Queries can only be added or edited while the dataset is a draft.",
    messageIncludes: [
      "queries can only be added while the dataset is draft",
      "queries can only be edited while the dataset is draft",
    ],
  },
  {
    code: "not_draft",
    message: "Judgments can only be added or edited while the dataset is a draft.",
    messageIncludes: [
      "judgments can only be added while the dataset is draft",
      "judgments can only be edited while the dataset is draft",
    ],
  },
  {
    code: "dataset_mismatch",
    message: "That query and corpus item do not belong to the same dataset.",
    messageIncludes: ["query and corpus item belong to different datasets"],
  },
  {
    code: "reason_required",
    message: "A reason is required.",
    messageIncludes: [
      "returning a dataset to draft requires a reason",
      "cancelling a run requires a reason",
      "requires a reason",
    ],
  },
  {
    code: "not_running",
    message: "Only a running evaluation run can be cancelled.",
    messageIncludes: ["only a running evaluation run can be cancelled"],
  },
  {
    code: "failure_content_immutable",
    message:
      "A failure annotation's category and source cannot be changed once created — only its status and notes.",
    messageIncludes: ["a failure annotation's core content is immutable", "core content is immutable"],
  },
  {
    code: "immutable",
    message: "This record cannot be changed.",
    messageIncludes: [
      "is already terminal",
      "immutable",
      "cannot be modified",
      "cannot be deleted",
      "a frozen dataset may only transition to archived",
      "a frozen dataset cannot return to",
      "an archived dataset is immutable",
    ],
  },
  extendRule(INVALID_VALUE_RULE, ["invalid status", "invalid review_status"]),
  {
    code: "duplicate",
    message: "A dataset with this logical name and version already exists.",
    messageIncludes: ["duplicate key value violates unique constraint"],
  },
  {
    code: "required_field_missing",
    message: "A required field is missing.",
    messageIncludes: ["logical_name is required", "title is required", "query_text is required"],
  },
  NOT_FOUND_RULE,
];

export const toRetrievalEvaluationError = createErrorMapper(
  (message, code) => new RetrievalEvaluationError(message, code),
  RULES
);
